from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> repo root, so the shared .env is found from any cwd.
REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """App configuration from environment variables or the repo-root .env file."""

    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    database_url: str = "postgresql+psycopg://localhost:5432/ascent"
    test_database_url: str = "postgresql+psycopg://localhost:5432/ascent_test"
    frontend_url: str = "http://localhost:5173"
    upload_dir: str = "uploads"
    cookie_secure: bool = False
    session_days: int = 30
    max_photo_bytes: int = 10 * 1024 * 1024

    @property
    def upload_path(self) -> Path:
        path = Path(self.upload_dir)
        return path if path.is_absolute() else REPO_ROOT / path


@lru_cache
def get_settings() -> Settings:
    return Settings()
