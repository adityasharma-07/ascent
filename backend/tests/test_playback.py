from tests.conftest import TINY_JPEG, register

DAY = "2026-12-03"


def block(client, title, start, needs_photo=True, notes=None):
    body = {
        "day": DAY,
        "title": title,
        "start_min": start,
        "end_min": start + 30,
        "needs_photo": needs_photo,
        "notes": notes,
    }
    return client.post("/api/blocks", json=body).json()


def with_photo(client, block_id):
    return client.post(
        f"/api/blocks/{block_id}/complete", files={"photo": ("p.jpg", TINY_JPEG, "image/jpeg")}
    ).json()


def test_playback_orders_the_days_photos(client, user):
    late = block(client, "Gym", 1080)
    early = block(client, "Breakfast", 480, notes="Oatmeal")
    with_photo(client, late["id"])
    with_photo(client, early["id"])
    block(client, "Not done", 600)
    tap = block(client, "Walk", 700, needs_photo=False)
    client.post(f"/api/blocks/{tap['id']}/complete")
    firefly_block = block(client, "Firefly: sunset", 1140)
    with_photo(client, firefly_block["id"])
    client.post(
        "/api/fireflies",
        data={"day": DAY, "title": "Ice cream", "caption": "Mint"},
        files=[("photos", ("p.jpg", TINY_JPEG, "image/jpeg"))],
    )

    playback = client.get(f"/api/days/{DAY}/playback").json()
    titles = [item["title"] for item in playback["items"]]
    assert titles == ["Breakfast", "Gym", "Firefly: sunset", "Ice cream"]
    assert playback["items"][0]["caption"] == "Oatmeal"
    assert playback["items"][3]["kind"] == "firefly"
    assert playback["summary"]["done"] == 4
    assert playback["summary"]["planned"] == 5
    assert playback["reflection"] is None


def test_reflection_is_saved_once_per_day_and_shows_in_playback(client, user):
    assert client.get(f"/api/days/{DAY}/reflection").json() is None
    first = client.put(
        f"/api/days/{DAY}/reflection",
        json={"mood": 4, "energy": 3, "best_part": "  Dinner with friends ", "hardest": ""},
    ).json()
    assert first["best_part"] == "Dinner with friends"
    assert first["hardest"] is None

    client.put(f"/api/days/{DAY}/reflection", json={"mood": 5, "tomorrow": "Finish lab 9"})
    saved = client.get(f"/api/days/{DAY}/reflection").json()
    assert (saved["mood"], saved["tomorrow"], saved["best_part"]) == (5, "Finish lab 9", None)
    assert client.get(f"/api/days/{DAY}/playback").json()["reflection"]["mood"] == 5


def test_reflection_validation_and_privacy(client, user):
    assert client.put(f"/api/days/{DAY}/reflection", json={"mood": 9}).status_code == 422
    client.put(f"/api/days/{DAY}/reflection", json={"mood": 2})
    client.post("/api/auth/logout")
    register(client, email="alex@example.com", name="Alex")
    assert client.get(f"/api/days/{DAY}/reflection").json() is None
    assert client.get(f"/api/days/{DAY}/playback").json()["items"] == []
