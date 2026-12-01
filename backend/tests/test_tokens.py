from app.services.tokens import user_for_token
from tests.conftest import register


def test_tokens_need_login(client):
    assert client.get("/api/tokens").status_code == 401


def test_create_shows_the_token_once(client, user, db):
    created = client.post("/api/tokens", json={"name": "Claude Desktop"}).json()
    assert created["token"].startswith("asc_")
    assert created["prefix"] == created["token"][:10]

    listed = client.get("/api/tokens").json()
    assert [t["name"] for t in listed] == ["Claude Desktop"]
    assert "token" not in listed[0]

    owner = user_for_token(db, created["token"])
    assert owner is not None and str(owner.id) == user["id"]
    assert client.get("/api/tokens").json()[0]["last_used_at"] is not None


def test_revoked_and_unknown_tokens_dont_work(client, user, db):
    created = client.post("/api/tokens", json={"name": "Cursor"}).json()
    assert client.delete(f"/api/tokens/{created['id']}").status_code == 204
    assert user_for_token(db, created["token"]) is None
    assert user_for_token(db, "asc_not-a-real-token") is None
    assert user_for_token(db, "Bearer something") is None


def test_tokens_are_private(client, user):
    created = client.post("/api/tokens", json={"name": "Mine"}).json()
    client.post("/api/auth/logout")
    register(client, email="alex@example.com", name="Alex")
    assert client.get("/api/tokens").json() == []
    assert client.delete(f"/api/tokens/{created['id']}").status_code == 404
