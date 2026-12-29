import io
import json
import zipfile

from tests.conftest import TINY_JPEG, register
from tests.test_fireflies import make_firefly


def add_block(client, day="2026-11-26", title="Lecture", start=600):
    body = {"day": day, "title": title, "category": "school", "start_min": start}
    response = client.post("/api/blocks", json={**body, "end_min": start + 60})
    assert response.status_code == 201, response.text
    return response.json()


def seed(client):
    block = add_block(client)
    client.post(
        f"/api/blocks/{block['id']}/complete", files={"photo": ("a.jpg", TINY_JPEG, "image/jpeg")}
    )
    client.post("/api/days/2026-11-26/water")
    client.post("/api/days/2026-11-26/water")
    client.put("/api/days/2026-11-26/reflection", json={"best_part": "Lunch"})
    client.put("/api/progress/review/2026-11-26", json={"went_well": "Gym"})
    client.post("/api/captures", json={"text": "Buy batteries"})
    make_firefly(client, title="Card shop", photos=2)


def export(client) -> bytes:
    response = client.get("/api/archive")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    return response.content


def restore(client, data: bytes):
    return client.post("/api/archive/restore", files={"file": ("a.zip", data, "application/zip")})


def test_export_has_a_manifest_and_the_media(client, user):
    seed(client)
    with zipfile.ZipFile(io.BytesIO(export(client))) as zf:
        manifest = json.loads(zf.read("archive.json"))
        assert len(manifest["blocks"]) == 1
        assert manifest["water"] == [{"day": "2026-11-26", "quarters": 2}]
        assert len(manifest["fireflies"]) == 1
        assert len(manifest["media"]) == 3
        for item in manifest["media"]:
            assert zf.read(item["file"]) == TINY_JPEG


def test_restore_into_a_fresh_account_brings_everything_back(client, user):
    seed(client)
    data = export(client)
    register(client, "new@example.com", "New")
    result = restore(client, data).json()
    assert result["added"]["blocks"] == 1
    assert result["added"]["photos"] == 3
    day = client.get("/api/days/2026-11-26").json()
    assert day["blocks"][0]["title"] == "Lecture"
    assert day["blocks"][0]["state"] == "done"
    assert day["water_quarters"] == 2
    fireflies = client.get("/api/fireflies").json()
    assert len(fireflies[0]["photo_ids"]) == 2
    assert client.get(f"/api/photos/{fireflies[0]['photo_ids'][0]}").content == TINY_JPEG
    assert client.get("/api/progress/review/2026-11-26").json()["went_well"] == "Gym"
    assert client.get("/api/captures").json()[0]["text"] == "Buy batteries"


def test_restoring_twice_adds_nothing(client, user):
    seed(client)
    data = export(client)
    again = restore(client, data).json()
    assert again["added"] == {}
    assert again["skipped"]["blocks"] == 1
    assert len(client.get("/api/fireflies").json()) == 1
    assert client.get("/api/days/2026-11-26").json()["water_quarters"] == 2


def test_restore_never_overwrites_what_is_there(client, user):
    seed(client)
    data = export(client)
    client.put("/api/days/2026-11-26/reflection", json={"best_part": "Changed my mind"})
    restore(client, data)
    assert client.get("/api/days/2026-11-26/reflection").json()["best_part"] == "Changed my mind"


def test_rejects_things_that_are_not_archives(client, user):
    assert restore(client, b"not a zip").status_code == 422
    empty = io.BytesIO()
    with zipfile.ZipFile(empty, "w") as zf:
        zf.writestr("other.txt", "hello")
    assert restore(client, empty.getvalue()).status_code == 422


def test_media_outside_the_manifest_is_ignored(client, user):
    seed(client)
    buffer = io.BytesIO(export(client))
    out = io.BytesIO()
    with zipfile.ZipFile(buffer) as src, zipfile.ZipFile(out, "w") as dst:
        for name in src.namelist():
            dst.writestr(name, src.read(name))
        dst.writestr("../../evil.jpg", b"x")
    register(client, "new@example.com", "New")
    assert restore(client, out.getvalue()).status_code == 200


def test_archive_needs_login(client):
    assert client.get("/api/archive").status_code == 401
    assert restore(client, b"x").status_code == 401
