from datetime import date

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database.session import get_db
from app.models import User, WaterLog
from app.schemas.blocks import BlockOut, DaySummary, Rings
from app.schemas.days import Playback, ReflectionIn, ReflectionOut
from app.services import blocks as svc
from app.services import days as days_svc
from app.services import settings as settings_svc
from app.services import tools as tools_svc

router = APIRouter(prefix="/api/days", tags=["days"])


def _summary(db: Session, user: User, day: date) -> DaySummary:
    blocks = svc.blocks_for_day(db, user, day)
    quarters = svc.water_quarters(db, user, day)
    goal = settings_svc.water_goal_quarters(db, user)
    score = svc.day_score(blocks, quarters, goal)
    return DaySummary(
        day=day,
        score=score.score,
        rings=Rings(body=score.body, mind=score.mind, life=score.life),
        water_quarters=quarters,
        water_goal_quarters=goal,
        recovered=tools_svc.is_recovered(db, user, day, blocks),
        blocks=[BlockOut.model_validate(b) for b in blocks],
    )


@router.get("/{day}", response_model=DaySummary)
def get_day(
    day: date, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> DaySummary:
    return _summary(db, user, day)


@router.post("/{day}/water", response_model=DaySummary, status_code=status.HTTP_201_CREATED)
def log_water(
    day: date, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> DaySummary:
    db.add(WaterLog(user_id=user.id, day=day))
    db.commit()
    return _summary(db, user, day)


@router.delete("/{day}/water/last", response_model=DaySummary)
def undo_water(
    day: date, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> DaySummary:
    svc.undo_water(db, user, day)
    db.commit()
    return _summary(db, user, day)


@router.get("/{day}/playback", response_model=Playback)
def get_playback(
    day: date, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> Playback:
    return days_svc.playback(db, user, day)


@router.get("/{day}/reflection", response_model=ReflectionOut | None)
def get_reflection(
    day: date, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> ReflectionOut | None:
    reflection = days_svc.get_reflection(db, user, day)
    return ReflectionOut.model_validate(reflection) if reflection else None


@router.put("/{day}/reflection", response_model=ReflectionOut)
def save_reflection(
    day: date,
    body: ReflectionIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> ReflectionOut:
    reflection = days_svc.save_reflection(db, user, day, body)
    db.commit()
    return ReflectionOut.model_validate(reflection)
