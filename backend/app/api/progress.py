from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database.session import get_db
from app.models import User
from app.schemas.progress import Progress
from app.schemas.review import JournalEntry, ReviewIn, ReviewOut
from app.services import progress as svc
from app.services import review as review_svc

router = APIRouter(prefix="/api/progress", tags=["progress"])


@router.get("", response_model=Progress)
def get_progress(
    end: date, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> Progress:
    """The 30 days ending on `end` (the client's today)."""
    return svc.progress(db, user, end)


@router.get("/review/{week}", response_model=ReviewOut | None)
def get_review(
    week: date, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> ReviewOut | None:
    """The review for the week containing `week`."""
    review = review_svc.get_review(db, user, week)
    return ReviewOut.model_validate(review) if review else None


@router.put("/review/{week}", response_model=ReviewOut)
def save_review(
    week: date, body: ReviewIn, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> ReviewOut:
    review = review_svc.save_review(db, user, week, body)
    db.commit()
    return ReviewOut.model_validate(review)


@router.get("/journal", response_model=list[JournalEntry])
def journal(
    q: str | None = Query(default=None, max_length=100),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> list[JournalEntry]:
    return [JournalEntry.model_validate(r) for r in review_svc.journal(db, user, q)]
