DAY = "2026-11-26"

FULL = {
    "bottles": 4,
    "timezone": "America/New_York",
    "wake_min": 420,
    "bed_min": 1400,
    "block_reminders": True,
    "water_reminders": False,
    "planning_reminder": True,
    "planning_min": 1260,
    "lead_min": 10,
    "ambient_fireflies": False,
    "rough_day_offer": True,
    "vacation_until": None,
}


def test_settings_need_login(client):
    assert client.get("/api/settings").status_code == 401


def test_defaults_before_anything_is_saved(client, user):
    body = client.get("/api/settings").json()
    assert body["bottles"] == 3
    assert body["lead_min"] == 5


def test_settings_round_trip(client, user):
    assert client.put("/api/settings", json=FULL).status_code == 200
    assert client.get("/api/settings").json() == FULL


def test_unknown_timezone_is_rejected(client, user):
    assert client.put("/api/settings", json={**FULL, "timezone": "Mars/Base"}).status_code == 422


def test_bottle_count_changes_the_water_goal(client, user):
    assert client.get(f"/api/days/{DAY}").json()["water_goal_quarters"] == 12
    client.put("/api/settings", json=FULL)
    assert client.get(f"/api/days/{DAY}").json()["water_goal_quarters"] == 16
