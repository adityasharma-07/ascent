from tests.conftest import TINY_JPEG, register

DAY = "2026-11-26"


def make_block(client, title="Study block", **extra):
    body = {"day": DAY, "title": title, "category": "school", "start_min": 600, "end_min": 660}
    response = client.post("/api/blocks", json=body | extra)
    assert response.status_code == 201, response.text
    return response.json()


def test_blocks_need_login(client):
    assert client.get("/api/blocks", params={"day": DAY}).status_code == 401


def test_every_block_needs_a_photo_by_default(client, user):
    block = make_block(client)
    assert block["needs_photo"] is True
    refused = client.post(f"/api/blocks/{block['id']}/complete")
    assert refused.status_code == 422

    done = client.post(
        f"/api/blocks/{block['id']}/complete",
        files={"photo": ("proof.jpg", TINY_JPEG, "image/jpeg")},
    )
    assert done.status_code == 200
    assert done.json()["state"] == "done"
    photo = client.get(f"/api/photos/{done.json()['photo_id']}")
    assert photo.status_code == 200
    assert photo.content == TINY_JPEG


def test_photo_opt_out_is_remembered_by_title(client, user):
    block = make_block(client, title="Wind down")
    client.patch(f"/api/blocks/{block['id']}", json={"needs_photo": False})
    tomorrow = make_block(client, title="  wind   DOWN ", day="2026-11-27")
    assert tomorrow["needs_photo"] is False
    assert client.post(f"/api/blocks/{tomorrow['id']}/complete").status_code == 200

    one_off = make_block(client, title="Errands")
    client.patch(
        f"/api/blocks/{one_off['id']}", json={"needs_photo": False, "remember_photo_choice": False}
    )
    assert make_block(client, title="Errands")["needs_photo"] is True


def test_only_images_are_accepted(client, user):
    block = make_block(client)
    response = client.post(
        f"/api/blocks/{block['id']}/complete", files={"photo": ("x.txt", b"hi", "text/plain")}
    )
    assert response.status_code == 415


def test_users_cannot_see_or_touch_each_others_blocks(client, user):
    block = make_block(client)
    done = client.post(
        f"/api/blocks/{block['id']}/complete",
        files={"photo": ("proof.jpg", TINY_JPEG, "image/jpeg")},
    ).json()

    client.post("/api/auth/logout")
    register(client, email="alex@example.com", name="Alex")
    assert client.get("/api/blocks", params={"day": DAY}).json() == []
    assert client.patch(f"/api/blocks/{block['id']}", json={"title": "mine"}).status_code == 404
    assert client.delete(f"/api/blocks/{block['id']}").status_code == 404
    assert client.get(f"/api/photos/{done['photo_id']}").status_code == 404


def test_end_must_be_after_start(client, user):
    response = client.post(
        "/api/blocks",
        json={"day": DAY, "title": "Bad", "start_min": 600, "end_min": 600},
    )
    assert response.status_code == 422
    block = make_block(client)
    assert client.patch(f"/api/blocks/{block['id']}", json={"end_min": 500}).status_code == 422


def test_skip_toggles_and_uncomplete_resets(client, user):
    block = make_block(client, needs_photo=False)
    assert client.post(f"/api/blocks/{block['id']}/skip").json()["state"] == "skipped"
    assert client.post(f"/api/blocks/{block['id']}/skip").json()["state"] == "planned"
    client.post(f"/api/blocks/{block['id']}/complete")
    undone = client.post(f"/api/blocks/{block['id']}/uncomplete").json()
    assert undone["state"] == "planned" and undone["completed_at"] is None


def test_csv_import_replaces_unfinished_and_keeps_done(client, user):
    keep = make_block(client, title="Morning run", needs_photo=False)
    client.post(f"/api/blocks/{keep['id']}/complete")
    make_block(client, title="Old plan")

    csv = (
        "date,start_time,end_time,title,category,notes,reminder_minutes,proof_type,is_optional\n"
        f"{DAY},16:15,16:30,Study block,school,,5,checkin,false\n"
        f"{DAY},18:20,19:30,Dinner,social,,5,none,false\n"
    )
    result = client.post("/api/blocks/import", files={"file": ("plan.csv", csv, "text/csv")})
    assert result.status_code == 200
    assert result.json()["imported"] == 2

    blocks = client.get("/api/blocks", params={"day": DAY}).json()
    assert [b["title"] for b in blocks] == ["Morning run", "Study block", "Dinner"]
    by_title = {b["title"]: b for b in blocks}
    assert by_title["Study block"]["needs_photo"] is True, "checkin keeps the photo default"
    assert by_title["Dinner"]["needs_photo"] is False, "proof_type none means no photo needed"
