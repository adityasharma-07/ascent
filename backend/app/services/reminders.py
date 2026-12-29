"""Works out which notifications are due now and sends each one once."""

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import session as database
from app.models import Block, BlockState, Timer, User, UserSettings
from app.models.push import PushSubscription, SentReminder
from app.services import blocks as blocks_svc
from app.services import push

log = logging.getLogger("ascent.reminders")

# A reminder is still worth sending this long after its moment, because the
# server may have been asleep when it came due.
LATE_MIN = 10
WATER_HOURS = (10, 12, 14, 16, 18, 20)


@dataclass
class Due:
    key: str
    title: str
    body: str
    url: str = "/"


def local_plan_day(now: datetime) -> tuple[date, int]:
    """The plan day for a local time and the minutes into it. Before 4am still
    belongs to the night before, and its minutes run past 1440."""
    minutes = now.hour * 60 + now.minute
    if now.hour < 4:
        return now.date() - timedelta(days=1), minutes + 1440
    return now.date(), minutes


def _due_for(db: Session, user_id, cfg: UserSettings, now_utc: datetime) -> list[Due]:
    now = now_utc.astimezone(ZoneInfo(cfg.timezone))
    day, minute = local_plan_day(now)
    if cfg.vacation_until is not None and cfg.vacation_until >= day:
        return []
    due: list[Due] = []

    if cfg.block_reminders:
        blocks = db.scalars(
            select(Block).where(
                Block.user_id == user_id, Block.day == day, Block.state == BlockState.planned
            )
        )
        for b in blocks:
            if b.start_min - cfg.lead_min <= minute < b.start_min + LATE_MIN:
                when = "now" if minute >= b.start_min else f"in {b.start_min - minute} min"
                due.append(Due(f"block:{b.id}", b.title, f"Starts {when}."))

    if cfg.water_reminders and cfg.wake_min <= now.hour * 60 + now.minute < cfg.bed_min:
        for hour in WATER_HOURS:
            slot = hour * 60
            if slot <= now.hour * 60 + now.minute < slot + LATE_MIN and slot >= cfg.wake_min:
                quarters = blocks_svc.water_quarters(db, _User(user_id), day)
                goal = cfg.bottles * 4
                span = max(cfg.bed_min - cfg.wake_min, 1)
                expected = goal * (slot - cfg.wake_min) / span
                if quarters < expected - 0.5:
                    due.append(
                        Due(
                            f"water:{day}:{hour}",
                            "Water",
                            f"{quarters / 4:g} of {cfg.bottles} bottles so far.",
                        )
                    )

    if cfg.planning_reminder and cfg.planning_min <= minute < cfg.planning_min + LATE_MIN:
        tomorrow = day + timedelta(days=1)
        planned = db.scalar(
            select(Block.id).where(Block.user_id == user_id, Block.day == tomorrow).limit(1)
        )
        if planned is None:
            due.append(Due(f"plan:{tomorrow}", "Plan tomorrow", "Nothing is planned yet."))
    return due


class _User:
    """The few fields the block service reads, without loading a User row."""

    def __init__(self, user_id):
        self.id = user_id


def run_once(db: Session, now_utc: datetime | None = None) -> int:
    """Send every notification that is due and has not gone out yet. Returns the count."""
    now_utc = now_utc or datetime.now(UTC)
    subscribed = set(db.scalars(select(PushSubscription.user_id).distinct()))
    sent = 0
    for user_id in subscribed:
        cfg = db.get(UserSettings, user_id)
        if cfg is None or db.get(User, user_id) is None:
            continue
        for item in _due_for(db, user_id, cfg, now_utc):
            db.add(SentReminder(user_id=user_id, key=item.key))
            try:
                db.commit()
            except IntegrityError:
                db.rollback()  # already sent
                continue
            sent += push.notify(db, user_id, item.title, item.body, item.url)
    return sent


TIMER_TITLES = {"nap": "Nap is up", "shower": "Shower time is up", "scroll": "Scroll time is up"}


def run_timers(db: Session, now_utc: datetime | None = None) -> int:
    """Notify for timers that have ended. A timer is marked first, so it is never sent twice."""
    now_utc = now_utc or datetime.now(UTC)
    ended = db.scalars(
        select(Timer).where(
            Timer.notified.is_(False), Timer.dismissed.is_(False), Timer.ends_at <= now_utc
        )
    ).all()
    sent = 0
    for timer in ended:
        timer.notified = True
        db.commit()
        sent += push.notify(db, timer.user_id, TIMER_TITLES.get(timer.kind, "Timer"), "Time's up.")
    return sent


async def loop(interval_s: int = 60) -> None:
    """Checks every minute. A failure is logged and the loop carries on."""
    while True:
        try:
            await asyncio.to_thread(_tick)
        except Exception:
            log.exception("reminder check failed")
        await asyncio.sleep(interval_s)


def _tick() -> None:
    with database.SessionLocal() as db:
        run_once(db)
        run_timers(db)
