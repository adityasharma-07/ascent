from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

import app.models
from app.core.config import get_settings
from app.database import session as database
from app.database.base import Base
from app.database.session import get_db, make_engine
from app.main import app

# Tests use a separate Postgres database (TEST_DATABASE_URL) and never touch dev data.
test_engine = make_engine(get_settings().test_database_url)
TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)

# A 1x1 JPEG, enough for upload tests.
TINY_JPEG = bytes.fromhex(
    "ffd8ffe000104a46494600010100000100010000ffdb004300080606070605080707070909080a0c140d0c0b0b0c"
    "1912130f141d1a1f1e1d1a1c1c20242e2720222c231c1c2837292c30313434341f27393d38323c2e333432ffc0000b"
    "080001000101011100ffc4001f0000010501010101010100000000000000000102030405060708090a0bffda0008"
    "010100003f00d2cf20ffd9"
)


@pytest.fixture(scope="session", autouse=True)
def _create_schema() -> Iterator[None]:
    Base.metadata.drop_all(test_engine)
    Base.metadata.create_all(test_engine)
    yield
    Base.metadata.drop_all(test_engine)


@pytest.fixture(autouse=True)
def _clean_tables() -> Iterator[None]:
    yield
    table_names = ", ".join(t.name for t in Base.metadata.sorted_tables)
    with test_engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {table_names} RESTART IDENTITY CASCADE"))


@pytest.fixture(autouse=True)
def _no_reminder_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "reminders_enabled", False)


@pytest.fixture(autouse=True)
def _test_sessions(monkeypatch: pytest.MonkeyPatch) -> None:
    # Code that opens its own sessions (the MCP tools) gets the test database too.
    monkeypatch.setattr(database, "SessionLocal", TestingSessionLocal)


@pytest.fixture(autouse=True)
def _tmp_uploads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "upload_dir", str(tmp_path / "uploads"))


@pytest.fixture
def db() -> Iterator[Session]:
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


def _client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def client() -> Iterator[TestClient]:
    def override_get_db() -> Iterator[Session]:
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with _client() as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register(client: TestClient, email: str = "sam@example.com", name: str = "Sam") -> dict:
    response = client.post(
        "/api/auth/register",
        json={"email": email, "display_name": name, "password": "correct horse battery"},
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def user(client: TestClient) -> dict:
    """A registered, logged-in user (the session cookie lives on `client`)."""
    return register(client)
