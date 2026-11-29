from tests.conftest import register


def test_register_logs_you_in(client):
    user = register(client)
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == user["email"]


def test_duplicate_email_is_rejected_case_insensitively(client):
    register(client, email="sam@example.com")
    again = client.post(
        "/api/auth/register",
        json={"email": "SAM@example.com", "display_name": "Sam", "password": "another password"},
    )
    assert again.status_code == 409


def test_login_and_logout(client):
    register(client)
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401

    bad = client.post("/api/auth/login", json={"email": "sam@example.com", "password": "nope nope"})
    assert bad.status_code == 401
    good = client.post(
        "/api/auth/login", json={"email": "sam@example.com", "password": "correct horse battery"}
    )
    assert good.status_code == 200
    assert client.get("/api/auth/me").status_code == 200


def test_short_password_rejected(client):
    response = client.post(
        "/api/auth/register",
        json={"email": "a@example.com", "display_name": "A", "password": "short"},
    )
    assert response.status_code == 422


def test_me_needs_login(client):
    assert client.get("/api/auth/me").status_code == 401
