from datetime import UTC, datetime, timedelta

from app.models import Timer
from app.services import push, reminders
from tests.conftest import TINY_JPEG, register

DAY = "2026-11-26"


def add_block(client, title, start, end=None):
    body = {"day": DAY, "title": title, "category": "other", "start_min": start}
    return client.post("/api/blocks", json={**body, "end_min": end or start + 30}).json()


def test_captures_round_trip_and_are_private(client, user):
    made = client.post("/api/captures", json={"text": "email the TA"}).json()
    assert [c["text"] for c in client.get("/api/captures").json()] == ["email the TA"]
    client.post("/api/auth/logout")
    register(client, email="other@example.com", name="Other")
    assert client.get("/api/captures").json() == []
    assert client.delete(f"/api/captures/{made['id']}").status_code == 404


def test_capture_can_be_deleted(client, user):
    made = client.post("/api/captures", json={"text": "x"}).json()
    assert client.delete(f"/api/captures/{made['id']}").status_code == 204
    assert client.get("/api/captures").json() == []


def test_starting_a_timer_replaces_the_running_one(client, user):
    first = client.post("/api/timers", json={"kind": "nap", "minutes": 20}).json()
    second = client.post("/api/timers", json={"kind": "shower", "minutes": 10}).json()
    assert [t["id"] for t in client.get("/api/timers").json()] == [second["id"]]
    assert client.delete(f"/api/timers/{second['id']}").status_code == 204
    assert client.get("/api/timers").json() == []
    assert first["kind"] == "nap"


def test_timer_rejects_unknown_kind(client, user):
    assert client.post("/api/timers", json={"kind": "swim", "minutes": 5}).status_code == 422


def test_ended_timer_notifies_once(client, user, db, monkeypatch):
    calls = []
    monkeypatch.setattr(push, "send_push", lambda **kw: calls.append(kw))
    client.post(
        "/api/push/subscribe",
        json={"endpoint": "https://push.example/z", "keys": {"p256dh": "k", "auth": "a"}},
    )
    client.post("/api/timers", json={"kind": "nap", "minutes": 20})
    later = datetime.now(UTC) + timedelta(minutes=21)
    assert reminders.run_timers(db, later) == 1
    assert reminders.run_timers(db, later) == 0
    assert "Nap is up" in calls[0]["data"]
    assert db.query(Timer).one().notified


def test_recovery_counts_once_something_is_finished_after_it(client, user):
    block = add_block(client, "Lunch", 720)
    assert client.get(f"/api/days/{DAY}").json()["recovered"] is False
    client.post(f"/api/days/{DAY}/recover", json={"steps_done": 3})
    assert client.get(f"/api/days/{DAY}").json()["recovered"] is False
    client.post(
        f"/api/blocks/{block['id']}/complete", files={"photo": ("p.jpg", TINY_JPEG, "image/jpeg")}
    )
    assert client.get(f"/api/days/{DAY}").json()["recovered"] is True


def test_shift_moves_only_unfinished_blocks_from_the_cutoff(client, user):
    early = add_block(client, "Early", 480)
    late = add_block(client, "Late", 900)
    out = client.post(f"/api/days/{DAY}/shift", json={"minutes": 45, "from_min": 600}).json()
    assert out["moved"] == 1
    blocks = {b["title"]: b for b in client.get(f"/api/days/{DAY}").json()["blocks"]}
    assert blocks["Early"]["start_min"] == early["start_min"]
    assert blocks["Late"]["start_min"] == late["start_min"] + 45


def test_reflection_keeps_the_new_questions(client, user):
    body = {"best_part": "a", "hardest": "b", "did": "c", "learned": "d", "tomorrow": "e"}
    client.put(f"/api/days/{DAY}/reflection", json=body)
    saved = client.get(f"/api/days/{DAY}/reflection").json()
    assert (saved["did"], saved["learned"]) == ("c", "d")
