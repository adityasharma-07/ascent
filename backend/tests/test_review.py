from tests.conftest import register


def put_reflection(client, day, **fields):
    assert client.put(f"/api/days/{day}/reflection", json=fields).status_code == 200


def test_review_is_keyed_by_the_monday(client, user):
    saved = client.put(
        "/api/progress/review/2026-11-26", json={"went_well": "Gym", "adjustment": "Sleep"}
    )
    assert saved.json()["week_start"] == "2026-11-23"
    for day in ("2026-11-23", "2026-11-29"):
        assert client.get(f"/api/progress/review/{day}").json()["went_well"] == "Gym"
    assert client.get("/api/progress/review/2026-11-30").json() is None


def test_review_is_updated_not_duplicated_and_blank_clears(client, user):
    client.put("/api/progress/review/2026-11-26", json={"went_well": "Gym"})
    client.put("/api/progress/review/2026-11-24", json={"went_well": "  ", "broke_down": "Food"})
    review = client.get("/api/progress/review/2026-11-26").json()
    assert review["went_well"] is None
    assert review["broke_down"] == "Food"


def test_reviews_are_private(client, user):
    client.put("/api/progress/review/2026-11-26", json={"went_well": "Mine"})
    other = register(client, "other@example.com")
    assert other is not None
    assert client.get("/api/progress/review/2026-11-26").json() is None


def test_journal_lists_newest_first_and_searches(client, user):
    put_reflection(client, "2026-11-24", best_part="Finished the problem set")
    put_reflection(client, "2026-11-25", mood=3)
    put_reflection(client, "2026-11-26", learned="Binary search is subtle")
    entries = client.get("/api/progress/journal").json()
    assert [e["day"] for e in entries] == ["2026-11-26", "2026-11-24"]
    found = client.get("/api/progress/journal?q=BINARY").json()
    assert [e["day"] for e in found] == ["2026-11-26"]
