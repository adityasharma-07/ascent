import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database.session import get_db
from app.models import Capture, Timer, User
from app.schemas.tools import (
    CaptureIn,
    CaptureOut,
    RecoveryIn,
    ShiftIn,
    ShiftOut,
    TimerIn,
    TimerOut,
)
from app.services import blocks as blocks_svc
from app.services import tools as svc

router = APIRouter(prefix="/api", tags=["tools"])


@router.get("/captures", response_model=list[CaptureOut])
def list_captures(
    user: User = Depends(current_user), db: Session = Depends(get_db)
) -> list[Capture]:
    return svc.list_captures(db, user)


@router.post("/captures", response_model=CaptureOut, status_code=status.HTTP_201_CREATED)
def add_capture(
    body: CaptureIn, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> Capture:
    capture = Capture(user_id=user.id, text=body.text.strip())
    db.add(capture)
    db.commit()
    return capture


@router.delete("/captures/{capture_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_capture(
    capture_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> None:
    capture = svc.get_capture(db, user, capture_id)
    if capture is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Capture not found")
    db.delete(capture)
    db.commit()


@router.get("/timers", response_model=list[TimerOut])
def list_timers(user: User = Depends(current_user), db: Session = Depends(get_db)) -> list[Timer]:
    return svc.active_timers(db, user)


@router.post("/timers", response_model=TimerOut, status_code=status.HTTP_201_CREATED)
def start_timer(
    body: TimerIn, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> Timer:
    timer = svc.start_timer(db, user, body.kind, body.minutes)
    db.commit()
    return timer


@router.delete("/timers/{timer_id}", status_code=status.HTTP_204_NO_CONTENT)
def dismiss_timer(
    timer_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> None:
    timer = svc.get_timer(db, user, timer_id)
    if timer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Timer not found")
    timer.dismissed = True
    db.commit()


@router.post("/days/{day}/recover", status_code=status.HTTP_204_NO_CONTENT)
def finish_recovery(
    day: date, body: RecoveryIn, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> None:
    svc.record_recovery(db, user, day, body.steps_done)
    db.commit()


@router.post("/days/{day}/shift", response_model=ShiftOut)
def shift_day(
    day: date, body: ShiftIn, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> ShiftOut:
    blocks = blocks_svc.blocks_for_day(db, user, day)
    moved = svc.shift_unfinished(blocks, body.minutes, body.from_min)
    db.commit()
    return ShiftOut(moved=moved, day=day)
