from datetime import date

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database.session import get_db
from app.models import User, WaterLog
from app.schemas.blocks import BlockOut, DaySummary, Rings
from app.services import blocks as svc

router = APIRouter(prefix="/api/days", tags=["days"])


def _summary(db: Session, user: User, day: date) -> DaySummary:
    blocks = svc.blocks_for_day(db, user, day)
    quarters = svc.water_quarters(db, user, day)
    score = svc.day_score(blocks, quarters)
    return DaySummary(
        day=day,
        score=score.score,
        rings=Rings(body=score.body, mind=score.mind, life=score.life),
        water_quarters=quarters,
        water_goal_quarters=svc.WATER_GOAL_QUARTERS,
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
