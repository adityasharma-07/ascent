from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from pywebpush import WebPushException

from app.models.push import PushSubscription
from app.services import push, reminders

DAY = "2026-11-26"
NOW = datetime(2026, 11, 26, 14, 0, tzinfo=UTC)  # 840 minutes into the day in UTC

SETTINGS = {
    "bottles": 3,
    "timezone": "UTC",
    "wake_min": 450,
    "bed_min": 1380,
    "block_reminders": True,
    "water_reminders": False,
    "planning_reminder": False,
    "planning_min": 1290,
    "lead_min": 5,
    "ambient_fireflies": True,
    "rough_day_offer": True,
    "vacation_until": None,
}


@pytest.fixture
def sent(monkeypatch):
    calls = []
    monkeypatch.setattr(push, "send_push", lambda **kw: calls.append(kw))
    return calls


@pytest.fixture
def device(client, user):
    client.put("/api/settings", json=SETTINGS)
    client.post(
        "/api/push/subscribe",
        json={"endpoint": "https://push.example/abc", "keys": {"p256dh": "k", "auth": "a"}},
    )


def add_block(client, title, start, end=None, **extra):
    body = {
        "day": DAY,
        "title": title,
        "category": "other",
        "start_min": start,
        "end_min": end or start + 30,
        **extra,
    }
    return client.post("/api/blocks", json=body).json()


def test_public_key_is_stable(client):
    first = client.get("/api/push/key").json()["public_key"]
    assert client.get("/api/push/key").json()["public_key"] == first
    assert len(first) == 87  # an uncompressed P-256 point, base64url without padding


def test_subscribe_twice_keeps_one_row(client, user, db):
    body = {"endpoint": "https://push.example/abc", "keys": {"p256dh": "k", "auth": "a"}}
    assert client.post("/api/push/subscribe", json=body).status_code == 204
    assert client.post("/api/push/subscribe", json=body).status_code == 204
    assert db.query(PushSubscription).count() == 1
    client.post("/api/push/unsubscribe", json={"endpoint": body["endpoint"]})
    assert db.query(PushSubscription).count() == 0


def test_block_reminder_fires_once(client, device, db, sent):
    add_block(client, "Lunch", 843)  # 14:03
    assert reminders.run_once(db, NOW) == 1
    assert reminders.run_once(db, NOW) == 0
    assert "Lunch" in sent[0]["data"]


def test_done_and_skipped_blocks_are_not_reminded(client, device, db, sent):
    skipped = add_block(client, "Nap", 843)
    client.post(f"/api/blocks/{skipped['id']}/skip")
    assert reminders.run_once(db, NOW) == 0


def test_a_block_far_away_is_not_reminded(client, device, db, sent):
    add_block(client, "Dinner", 1100)
    assert reminders.run_once(db, NOW) == 0


def test_vacation_silences_everything(client, device, db, sent):
    client.put("/api/settings", json={**SETTINGS, "vacation_until": "2026-11-30"})
    add_block(client, "Lunch", 843)
    assert reminders.run_once(db, NOW) == 0


def test_water_reminder_only_when_behind(client, device, db, sent):
    client.put("/api/settings", json={**SETTINGS, "water_reminders": True})
    assert reminders.run_once(db, NOW) == 1  # nothing logged by 14:00
    assert "Water" in sent[0]["data"]
    sent.clear()
    later = datetime(2026, 11, 26, 16, 0, tzinfo=UTC)
    for _ in range(12):
        client.post(f"/api/days/{DAY}/water")
    assert reminders.run_once(db, later) == 0


def test_planning_reminder_when_tomorrow_is_empty(client, device, db, sent):
    client.put(
        "/api/settings",
        json={**SETTINGS, "planning_reminder": True, "planning_min": 840, "water_reminders": False},
    )
    assert reminders.run_once(db, NOW) == 1
    assert "Plan tomorrow" in sent[0]["data"]


def test_after_midnight_belongs_to_the_night_before(client, device, db, sent):
    add_block(client, "Late snack", 1470)  # 00:30 the next calendar day
    after = datetime(2026, 11, 27, 0, 27, tzinfo=UTC)
    assert reminders.run_once(db, after) == 1


def test_gone_subscription_is_deleted(client, device, db, monkeypatch):
    def gone(**kw):
        raise WebPushException("gone", response=SimpleNamespace(status_code=410))

    monkeypatch.setattr(push, "send_push", gone)
    add_block(client, "Lunch", 843)
    reminders.run_once(db, NOW)
    assert db.query(PushSubscription).count() == 0


def test_test_notification_needs_a_device(client, user):
    assert client.post("/api/push/test").status_code == 409
