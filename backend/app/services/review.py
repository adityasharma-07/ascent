from datetime import date, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Reflection, User
from app.models.review import WeeklyReview
from app.schemas.review import ReviewIn


def monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def get_review(db: Session, user: User, week: date) -> WeeklyReview | None:
    return db.scalar(
        select(WeeklyReview).where(
            WeeklyReview.user_id == user.id, WeeklyReview.week_start == monday(week)
        )
    )


def save_review(db: Session, user: User, week: date, body: ReviewIn) -> WeeklyReview:
    review = get_review(db, user, week) or WeeklyReview(user_id=user.id, week_start=monday(week))
    for field, value in body.model_dump().items():
        setattr(review, field, (value or "").strip() or None)
    db.add(review)
    return review


TEXT_FIELDS = ("best_part", "hardest", "did", "learned", "tomorrow")


def journal(db: Session, user: User, query: str | None, limit: int = 200) -> list[Reflection]:
    stmt = select(Reflection).where(Reflection.user_id == user.id)
    if query and query.strip():
        like = f"%{query.strip()}%"
        stmt = stmt.where(or_(*(getattr(Reflection, f).ilike(like) for f in TEXT_FIELDS)))
    else:
        # An entry with no words in it isn't worth listing.
        stmt = stmt.where(or_(*(getattr(Reflection, f).is_not(None) for f in TEXT_FIELDS)))
    return list(db.scalars(stmt.order_by(Reflection.day.desc()).limit(limit)))
