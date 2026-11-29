from pathlib import Path

from app.core.config import get_settings
from tests.conftest import TINY_JPEG, register


def make_firefly(client, title="Sunset walk", photos=1, **form):
    files = [("photos", (f"p{i}.jpg", TINY_JPEG, "image/jpeg")) for i in range(photos)]
    data = {"day": "2026-11-26", "title": title} | form
    response = client.post("/api/fireflies", data=data, files=files)
    assert response.status_code == 201, response.text
    return response.json()


def test_fireflies_need_login(client):
    assert client.get("/api/fireflies").status_code == 401


def test_create_keeps_photo_order(client, user):
    firefly = make_firefly(client, photos=3, caption="Golden hour")
    assert firefly["caption"] == "Golden hour"
    assert len(firefly["photo_ids"]) == 3
    assert client.get(f"/api/fireflies/{firefly['id']}").json()["photo_ids"] == firefly["photo_ids"]
    assert client.get(f"/api/photos/{firefly['photo_ids'][0]}").content == TINY_JPEG


def test_needs_between_one_and_ten_photos(client, user):
    none = client.post("/api/fireflies", data={"day": "2026-11-26", "title": "Empty"})
    assert none.status_code == 422
    files = [("photos", (f"p{i}.jpg", TINY_JPEG, "image/jpeg")) for i in range(11)]
    too_many = client.post(
        "/api/fireflies", data={"day": "2026-11-26", "title": "Lots"}, files=files
    )
    assert too_many.status_code == 422


def test_list_is_newest_first_and_filters_favorites(client, user):
    first = make_firefly(client, title="First")
    second = make_firefly(client, title="Second")
    client.patch(f"/api/fireflies/{first['id']}", json={"is_favorite": True})

    assert [f["title"] for f in client.get("/api/fireflies").json()] == ["Second", "First"]
    favorites = client.get("/api/fireflies", params={"favorites": True}).json()
    assert [f["id"] for f in favorites] == [first["id"]]
    assert second["is_favorite"] is False


def test_edit_title_and_caption(client, user):
    firefly = make_firefly(client)
    updated = client.patch(
        f"/api/fireflies/{firefly['id']}", json={"title": "Beach", "caption": "Windy"}
    ).json()
    assert (updated["title"], updated["caption"]) == ("Beach", "Windy")
    assert client.patch(f"/api/fireflies/{firefly['id']}", json={"title": ""}).status_code == 422


def test_delete_removes_photo_files(client, user):
    firefly = make_firefly(client, photos=2)
    uploads = Path(get_settings().upload_path)
    assert len(list(uploads.rglob("*.jpg"))) == 2

    assert client.delete(f"/api/fireflies/{firefly['id']}").status_code == 204
    assert client.get(f"/api/fireflies/{firefly['id']}").status_code == 404
    assert client.get(f"/api/photos/{firefly['photo_ids'][0]}").status_code == 404
    assert list(uploads.rglob("*.jpg")) == []


def test_other_users_cannot_reach_a_firefly(client, user):
    firefly = make_firefly(client)
    client.post("/api/auth/logout")
    register(client, email="alex@example.com", name="Alex")
    assert client.get("/api/fireflies").json() == []
    assert client.get(f"/api/fireflies/{firefly['id']}").status_code == 404
    assert client.patch(f"/api/fireflies/{firefly['id']}", json={"title": "x"}).status_code == 404
    assert client.delete(f"/api/fireflies/{firefly['id']}").status_code == 404
