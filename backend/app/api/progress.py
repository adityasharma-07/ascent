from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database.session import get_db
from app.models import User
from app.schemas.progress import Progress
from app.services import progress as svc

router = APIRouter(prefix="/api/progress", tags=["progress"])


@router.get("", response_model=Progress)
def get_progress(
    end: date, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> Progress:
    """The 30 days ending on `end` (the client's today)."""
    return svc.progress(db, user, end)
