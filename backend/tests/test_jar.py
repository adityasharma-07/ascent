import random

from app.models import Firefly, User
from app.services.fireflies import pull_from_jar
from tests.conftest import TINY_JPEG


def add(client, title):
    files = [("photos", ("p.jpg", TINY_JPEG, "image/jpeg"))]
    return client.post(
        "/api/fireflies", data={"day": "2026-11-26", "title": title}, files=files
    ).json()


def test_empty_jar_returns_no_content(client, user):
    assert client.get("/api/fireflies/jar").status_code == 204


def test_pull_skips_recent_ones(client, user):
    a, b, c = add(client, "A"), add(client, "B"), add(client, "C")
    for _ in range(10):
        pulled = client.get("/api/fireflies/jar", params={"recent": [a["id"], b["id"]]}).json()
        assert pulled["id"] == c["id"]


def test_when_all_are_recent_the_last_shown_still_isnt_repeated(client, user):
    a, b = add(client, "A"), add(client, "B")
    for _ in range(10):
        pulled = client.get("/api/fireflies/jar", params={"recent": [a["id"], b["id"]]}).json()
        assert pulled["id"] == a["id"]


def test_a_single_firefly_can_always_be_pulled(client, user):
    only = add(client, "Only")
    pulled = client.get("/api/fireflies/jar", params={"recent": [only["id"]]}).json()
    assert pulled["id"] == only["id"]


def test_pull_is_random_among_candidates(client, user, db):
    for title in "ABCD":
        add(client, title)
    owner = db.query(User).one()
    rng = random.Random(7)
    seen = {pull_from_jar(db, owner, [], rng).title for _ in range(40)}
    assert seen == {"A", "B", "C", "D"}
    assert db.query(Firefly).count() == 4
