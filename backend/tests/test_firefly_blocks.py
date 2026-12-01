from app.services.fireflies import firefly_title, is_firefly_block
from tests.conftest import TINY_JPEG

DAY = "2026-11-30"


def block(client, title, notes=None):
    body = {"day": DAY, "title": title, "category": "social", "start_min": 900, "end_min": 960}
    return client.post("/api/blocks", json=body | {"notes": notes}).json()


def complete_with_photo(client, block_id):
    return client.post(
        f"/api/blocks/{block_id}/complete", files={"photo": ("p.jpg", TINY_JPEG, "image/jpeg")}
    ).json()


def test_firefly_titles():
    assert is_firefly_block("Firefly — Pokémon Card Shop")
    assert is_firefly_block("firefly: arcade")
    assert not is_firefly_block("Lunch")
    assert firefly_title("Firefly — Pokémon Card Shop") == "Pokémon Card Shop"
    assert firefly_title("Firefly: arcade") == "arcade"
    assert firefly_title("Firefly") == "Firefly"


def test_completing_a_firefly_block_puts_it_in_the_jar(client, user):
    b = block(client, "Firefly — Card shop", notes="Found a holo")
    done = complete_with_photo(client, b["id"])

    jar = client.get("/api/fireflies").json()
    assert len(jar) == 1
    assert jar[0]["title"] == "Card shop"
    assert jar[0]["caption"] == "Found a holo"
    assert jar[0]["day"] == DAY
    assert jar[0]["photo_ids"] == [done["photo_id"]]


def test_it_only_goes_in_once(client, user):
    b = block(client, "Firefly: walk")
    complete_with_photo(client, b["id"])
    client.post(f"/api/blocks/{b['id']}/uncomplete")
    complete_with_photo(client, b["id"])
    assert len(client.get("/api/fireflies").json()) == 1


def test_other_blocks_and_photo_free_completions_stay_out(client, user):
    complete_with_photo(client, block(client, "Lunch")["id"])
    no_photo = block(client, "Firefly: sunset")
    client.patch(
        f"/api/blocks/{no_photo['id']}", json={"needs_photo": False, "remember_photo_choice": False}
    )
    client.post(f"/api/blocks/{no_photo['id']}/complete")
    assert client.get("/api/fireflies").json() == []


def test_deleting_the_jar_copy_keeps_the_blocks_photo(client, user):
    b = block(client, "Firefly: concert")
    done = complete_with_photo(client, b["id"])
    firefly = client.get("/api/fireflies").json()[0]

    assert client.delete(f"/api/fireflies/{firefly['id']}").status_code == 204
    assert client.get(f"/api/photos/{done['photo_id']}").status_code == 200
