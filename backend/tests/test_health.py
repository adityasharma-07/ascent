def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_health_db(client):
    assert client.get("/api/health/db").json() == {"status": "ok"}
