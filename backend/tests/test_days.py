from tests.conftest import TINY_JPEG

DAY = "2026-11-26"


def test_day_needs_login(client):
    assert client.get(f"/api/days/{DAY}").status_code == 401


def test_day_summary_scores_blocks_and_water(client, user):
    a = client.post(
        "/api/blocks",
        json={
            "day": DAY,
            "title": "Lecture",
            "category": "school",
            "start_min": 600,
            "end_min": 660,
        },
    ).json()
    client.post(
        "/api/blocks",
        json={"day": DAY, "title": "Gym", "category": "gym", "start_min": 1080, "end_min": 1140},
    )
    client.post(
        f"/api/blocks/{a['id']}/complete", files={"photo": ("p.jpg", TINY_JPEG, "image/jpeg")}
    )
    for _ in range(6):
        client.post(f"/api/days/{DAY}/water")

    summary = client.get(f"/api/days/{DAY}").json()
    assert summary["water_quarters"] == 6
    # 10 (lecture) + 0 (gym) + 5 (half the water) out of 30
    assert summary["score"] == 50
    assert summary["rings"]["mind"] == 1.0
    assert summary["rings"]["body"] == 0.25
    assert [b["title"] for b in summary["blocks"]] == ["Lecture", "Gym"]


def test_undo_water_removes_the_latest_quarter(client, user):
    client.post(f"/api/days/{DAY}/water")
    client.post(f"/api/days/{DAY}/water")
    assert client.delete(f"/api/days/{DAY}/water/last").json()["water_quarters"] == 1
    client.delete(f"/api/days/{DAY}/water/last")
    assert client.delete(f"/api/days/{DAY}/water/last").json()["water_quarters"] == 0
