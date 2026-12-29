"""Block and day queries. Each one filters by user, so ownership is checked here
rather than in every route."""

import uuid
from datetime import UTC, date, datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import Block, BlockState, PhotoOptOut, User, WaterLog
from app.models.block import task_key
from app.scoring import BlockFact, DayScore, score_day

WATER_GOAL_QUARTERS = 12  # 3 bottles x 4 quarters


class PhotoRequired(Exception):
    pass


def default_needs_photo(db: Session, user: User, title: str) -> bool:
    """Every task asks for a photo unless the user opted this task out."""
    opted_out = db.get(PhotoOptOut, (user.id, task_key(title)))
    return opted_out is None


def set_photo_opt_out(db: Session, user: User, title: str, opted_out: bool) -> None:
    key = task_key(title)
    existing = db.get(PhotoOptOut, (user.id, key))
    if opted_out and existing is None:
        db.add(PhotoOptOut(user_id=user.id, task_key=key))
    elif not opted_out and existing is not None:
        db.delete(existing)


def get_block(db: Session, user: User, block_id: uuid.UUID) -> Block | None:
    block = db.get(Block, block_id)
    return block if block is not None and block.user_id == user.id else None


def blocks_for_day(db: Session, user: User, day: date) -> list[Block]:
    stmt = (
        select(Block)
        .where(Block.user_id == user.id, Block.day == day)
        .order_by(Block.start_min, Block.created_at)
    )
    return list(db.scalars(stmt))


def complete(block: Block, photo_id: uuid.UUID | None = None, now: datetime | None = None) -> None:
    """Mark done. A block that needs a photo can't complete without one."""
    photo = photo_id or block.photo_id
    if block.needs_photo and photo is None:
        raise PhotoRequired
    block.state = BlockState.done
    block.photo_id = photo
    block.completed_at = now or datetime.now(UTC)


def uncomplete(block: Block) -> None:
    block.state = BlockState.planned
    block.completed_at = None


def water_quarters(db: Session, user: User, day: date) -> int:
    stmt = (
        select(func.count())
        .select_from(WaterLog)
        .where(WaterLog.user_id == user.id, WaterLog.day == day)
    )
    return db.scalar(stmt) or 0


def undo_water(db: Session, user: User, day: date) -> None:
    latest = db.scalar(
        select(WaterLog.id)
        .where(WaterLog.user_id == user.id, WaterLog.day == day)
        .order_by(WaterLog.logged_at.desc())
        .limit(1)
    )
    if latest is not None:
        db.execute(delete(WaterLog).where(WaterLog.id == latest))


def day_score(
    blocks: list[Block], quarters: int, goal_quarters: int = WATER_GOAL_QUARTERS
) -> DayScore:
    facts = [BlockFact(b.category, b.state.value, b.is_optional) for b in blocks]
    return score_day(facts, quarters, goal_quarters)
