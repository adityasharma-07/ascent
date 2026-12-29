from tests.test_fireflies import make_firefly


def block(client, day, title, start=600):
    body = {"day": day, "title": title, "category": "other", "start_min": start}
    return client.post("/api/blocks", json={**body, "end_min": start + 30}).json()


def test_archived_hidden_until_asked_for_and_never_pulled(client, user):
    keep = make_firefly(client, title="Keep")
    gone = make_firefly(client, title="Archived")
    client.patch(f"/api/fireflies/{gone['id']}", json={"is_archived": True})
    assert [f["id"] for f in client.get("/api/fireflies").json()] == [keep["id"]]
    both = client.get("/api/fireflies?archived=true").json()
    assert {f["id"] for f in both} == {keep["id"], gone["id"]}
    for _ in range(10):
        assert client.get("/api/fireflies/jar").json()["id"] == keep["id"]


def test_search_matches_title_and_caption(client, user):
    make_firefly(client, title="Card shop", caption="found a rare one")
    make_firefly(client, title="Beach")
    assert [f["title"] for f in client.get("/api/fireflies?q=card").json()] == ["Card shop"]
    assert [f["title"] for f in client.get("/api/fireflies?q=RARE").json()] == ["Card shop"]


def test_year_and_month_filters(client, user):
    make_firefly(client, title="Old", day="2025-03-10")
    make_firefly(client, title="New", day="2026-11-26")
    assert [f["title"] for f in client.get("/api/fireflies?year=2025").json()] == ["Old"]
    assert [f["title"] for f in client.get("/api/fireflies?month=11").json()] == ["New"]
    assert client.get("/api/fireflies?year=2025&month=11").json() == []


def test_on_this_day_only_earlier_years(client, user):
    make_firefly(client, title="Last year", day="2025-11-26")
    make_firefly(client, title="Same year", day="2026-11-26")
    make_firefly(client, title="Other date", day="2025-11-25")
    found = client.get("/api/fireflies/on-this-day?day=2026-11-26").json()
    assert [f["title"] for f in found] == ["Last year"]


def rough_setup(client, memories=10, score_blocks=True):
    for i in range(memories):
        make_firefly(client, title=f"Memory {i}")
    if score_blocks:
        block(client, "2026-11-25", "Lecture")  # planned but not done: scores 0


def test_rough_day_offer_after_a_low_day(client, user):
    rough_setup(client)
    first = client.get("/api/fireflies/rough-day?day=2026-11-26")
    assert first.status_code == 200
    again = client.get("/api/fireflies/rough-day?day=2026-11-26")
    assert again.json()["id"] == first.json()["id"]


def test_no_offer_without_enough_memories_or_a_plan(client, user):
    rough_setup(client, memories=9)
    assert client.get("/api/fireflies/rough-day?day=2026-11-26").status_code == 204
    rough_setup(client, memories=2, score_blocks=False)
    assert client.get("/api/fireflies/rough-day?day=2026-11-28").status_code == 204


def test_no_offer_when_switched_off(client, user):
    rough_setup(client)
    current = client.get("/api/settings").json()
    client.put("/api/settings", json={**current, "rough_day_offer": False})
    assert client.get("/api/fireflies/rough-day?day=2026-11-26").status_code == 204
