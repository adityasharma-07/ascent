"""Captures, timers, recoveries and shifting a day."""

import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Block, BlockState, Capture, Recovery, Timer, User


def list_captures(db: Session, user: User) -> list[Capture]:
    return list(
        db.scalars(
            select(Capture).where(Capture.user_id == user.id).order_by(Capture.created_at.desc())
        )
    )


def get_capture(db: Session, user: User, capture_id: uuid.UUID) -> Capture | None:
    capture = db.get(Capture, capture_id)
    return capture if capture and capture.user_id == user.id else None


def start_timer(db: Session, user: User, kind: str, minutes: int) -> Timer:
    now = datetime.now(UTC)
    # One running timer at a time: starting another replaces it.
    for old in active_timers(db, user):
        old.dismissed = True
    timer = Timer(
        user_id=user.id, kind=kind, minutes=minutes, ends_at=now + timedelta(minutes=minutes)
    )
    db.add(timer)
    db.flush()
    return timer


def active_timers(db: Session, user: User) -> list[Timer]:
    return list(
        db.scalars(
            select(Timer)
            .where(Timer.user_id == user.id, Timer.dismissed.is_(False))
            .order_by(Timer.started_at.desc())
        )
    )


def get_timer(db: Session, user: User, timer_id: uuid.UUID) -> Timer | None:
    timer = db.get(Timer, timer_id)
    return timer if timer and timer.user_id == user.id else None


def record_recovery(db: Session, user: User, day: date, steps_done: int) -> Recovery:
    recovery = Recovery(user_id=user.id, day=day, steps_done=steps_done)
    db.add(recovery)
    db.flush()
    return recovery


def is_recovered(db: Session, user: User, day: date, blocks: list[Block]) -> bool:
    """A reset counts once something is finished after it."""
    last = db.scalar(
        select(Recovery.finished_at)
        .where(Recovery.user_id == user.id, Recovery.day == day)
        .order_by(Recovery.finished_at.desc())
        .limit(1)
    )
    if last is None:
        return False
    return any(b.completed_at and b.completed_at > last for b in blocks)


def shift_unfinished(blocks: list[Block], minutes: int, from_min: int) -> int:
    """Move every unfinished block that starts at or after `from_min`."""
    moved = 0
    for block in blocks:
        if block.state == BlockState.planned and block.start_min >= from_min:
            block.start_min = max(0, block.start_min + minutes)
            block.end_min = max(block.start_min + 5, block.end_min + minutes)
            moved += 1
    return moved
