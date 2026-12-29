"""Streak, score averages and a 30-day history, from two queries for the whole range."""

from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Block, BlockState, User, WaterLog
from app.schemas.progress import Progress, ProgressDay
from app.services import settings as settings_svc
from app.services.blocks import day_score

DAYS = 30


def progress(db: Session, user: User, end: date) -> Progress:
    start = end - timedelta(days=DAYS - 1)
    goal = settings_svc.water_goal_quarters(db, user)
    by_day: dict[date, list[Block]] = defaultdict(list)
    for block in db.scalars(
        select(Block).where(Block.user_id == user.id, Block.day.between(start, end))
    ):
        by_day[block.day].append(block)
    water = dict(
        db.execute(
            select(WaterLog.day, func.count())
            .where(WaterLog.user_id == user.id, WaterLog.day.between(start, end))
            .group_by(WaterLog.day)
        ).all()
    )

    days = []
    for offset in range(DAYS):
        d = start + timedelta(days=offset)
        blocks = by_day[d]
        days.append(
            ProgressDay(
                day=d,
                score=day_score(blocks, water.get(d, 0), goal).score,
                done=sum(b.state == BlockState.done for b in blocks),
                planned=sum(b.state != BlockState.skipped for b in blocks),
                photos=sum(b.state == BlockState.done and b.photo_id is not None for b in blocks),
                water_quarters=water.get(d, 0),
            )
        )

    return Progress(
        days=days,
        streak=streak(days),
        average_7=average([d for d in days[-7:] if d.planned]),
        average_30=average([d for d in days if d.planned]),
        photos_30=sum(d.photos for d in days),
        water_goal_quarters=goal,
    )


def streak(days: list[ProgressDay]) -> int:
    """Consecutive days, ending today, with at least one block done. Today not
    being finished yet doesn't break it."""
    count = 0
    history = days[:-1] if days and days[-1].done == 0 else days
    for d in reversed(history):
        if d.done == 0:
            break
        count += 1
    return count


def average(days: list[ProgressDay]) -> int | None:
    """Mean score over days that had a plan; days with nothing planned don't count."""
    return round(sum(d.score for d in days) / len(days)) if days else None
