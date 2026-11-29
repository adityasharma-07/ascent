from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.frontend import mount_frontend


def test_host_database_urls_use_psycopg3():
    settings = Settings(database_url="postgres://u:p@db.example.com:5432/app")
    assert settings.database_url == "postgresql+psycopg://u:p@db.example.com:5432/app"
    explicit = Settings(database_url="postgresql+psycopg://localhost/ascent")
    assert explicit.database_url == "postgresql+psycopg://localhost/ascent"


def test_frontend_is_served_with_spa_fallback(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path / "index.html").write_text("<div id=root></div>")
    (tmp_path / "manifest.webmanifest").write_text("{}")

    app = FastAPI()

    @app.get("/api/ping")
    def ping() -> dict[str, str]:
        return {"ok": "yes"}

    mount_frontend(app, tmp_path)
    client = TestClient(app)

    assert client.get("/api/ping").json() == {"ok": "yes"}
    assert client.get("/assets/app.js").text == "console.log(1)"
    assert client.get("/manifest.webmanifest").text == "{}"
    assert client.get("/jar").text == "<div id=root></div>"
    assert client.get("/").text == "<div id=root></div>"
    assert client.get("/api/nope").status_code == 404
    assert client.get("/../../etc/passwd").text == "<div id=root></div>"
