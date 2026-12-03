from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import get_db

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/db")
def health_db(db: Session = Depends(get_db)) -> dict[str, str]:
    """Runs a query. An uptime monitor pings this so the free-tier database sees traffic too.

    Kept apart from /health, which Render uses as its health check and the Docker CI job
    calls without a database.
    """
    db.execute(text("select 1"))
    return {"status": "ok"}
