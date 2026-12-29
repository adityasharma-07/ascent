import random
import uuid
import zlib
from datetime import date, timedelta

from fastapi import UploadFile
from sqlalchemy import extract, or_, select
from sqlalchemy.orm import Session

from app.models import Block, BlockState, Firefly, FireflyPhoto, Photo, User
from app.services import blocks as blocks_svc
from app.services import photos
from app.services import settings as settings_svc


def get_firefly(db: Session, user: User, firefly_id: uuid.UUID) -> Firefly | None:
    firefly = db.get(Firefly, firefly_id)
    return firefly if firefly is not None and firefly.user_id == user.id else None


def list_fireflies(
    db: Session,
    user: User,
    favorites_only: bool = False,
    include_archived: bool = False,
    query: str | None = None,
    year: int | None = None,
    month: int | None = None,
) -> list[Firefly]:
    stmt = select(Firefly).where(Firefly.user_id == user.id)
    if favorites_only:
        stmt = stmt.where(Firefly.is_favorite.is_(True))
    if not include_archived:
        stmt = stmt.where(Firefly.is_archived.is_(False))
    if query and query.strip():
        like = f"%{query.strip()}%"
        stmt = stmt.where(or_(Firefly.title.ilike(like), Firefly.caption.ilike(like)))
    if year is not None:
        stmt = stmt.where(extract("year", Firefly.day) == year)
    if month is not None:
        stmt = stmt.where(extract("month", Firefly.day) == month)
    return list(db.scalars(stmt.order_by(Firefly.day.desc(), Firefly.created_at.desc())))


def on_this_day(db: Session, user: User, day: date) -> list[Firefly]:
    """Fireflies from this date in earlier years."""
    stmt = select(Firefly).where(
        Firefly.user_id == user.id,
        Firefly.is_archived.is_(False),
        extract("month", Firefly.day) == day.month,
        extract("day", Firefly.day) == day.day,
        extract("year", Firefly.day) < day.year,
    )
    return list(db.scalars(stmt.order_by(Firefly.day.desc())))


ROUGH_DAY_SCORE = 40
ROUGH_DAY_MIN_MEMORIES = 10


def rough_day_offer(db: Session, user: User, day: date) -> Firefly | None:
    """After a low-scoring day, one memory to open today. The pick depends only on
    the user and the date, so it is the same one all day."""
    if not settings_svc.get_settings(db, user).rough_day_offer:
        return None
    yesterday = day - timedelta(days=1)
    blocks = blocks_svc.blocks_for_day(db, user, yesterday)
    if not any(b.state != BlockState.skipped for b in blocks):
        return None
    goal = settings_svc.water_goal_quarters(db, user)
    score = blocks_svc.day_score(blocks, blocks_svc.water_quarters(db, user, yesterday), goal)
    if score.score > ROUGH_DAY_SCORE:
        return None
    memories = sorted(list_fireflies(db, user), key=lambda f: str(f.id))
    if len(memories) < ROUGH_DAY_MIN_MEMORIES:
        return None
    return memories[zlib.crc32(f"{user.id}{day}".encode()) % len(memories)]


async def create_firefly(
    db: Session,
    user: User,
    day: date,
    title: str,
    caption: str | None,
    uploads: list[UploadFile],
) -> Firefly:
    firefly = Firefly(user_id=user.id, day=day, title=title.strip(), caption=caption or None)
    db.add(firefly)
    db.flush()
    for index, upload in enumerate(uploads):
        photo = await photos.save_upload(db, user, upload, allow_video=True)
        firefly.photos.append(FireflyPhoto(photo_id=photo.id, sort_index=index))
    return firefly


def is_firefly_block(title: str) -> bool:
    return title.strip().lower().startswith("firefly")


def firefly_title(block_title: str) -> str:
    """'Firefly — Card shop' -> 'Card shop'."""
    rest = block_title.strip()[len("firefly") :].lstrip(" -:|\u2014\u2013")
    return rest or "Firefly"


def save_from_block(db: Session, user: User, block: Block) -> Firefly | None:
    """Put a completed Firefly block into the jar, once, sharing the block's photo."""
    if not is_firefly_block(block.title) or block.photo_id is None:
        return None
    if db.scalar(select(Firefly).where(Firefly.block_id == block.id)) is not None:
        return None
    firefly = Firefly(
        user_id=user.id,
        day=block.day,
        title=firefly_title(block.title)[:120],
        caption=block.notes,
        block_id=block.id,
    )
    firefly.photos.append(FireflyPhoto(photo_id=block.photo_id, sort_index=0))
    db.add(firefly)
    return firefly


def delete_firefly(db: Session, firefly: Firefly) -> None:
    photo_ids = [link.photo_id for link in firefly.photos]
    db.delete(firefly)
    db.flush()
    for photo_id in photo_ids:
        # A photo shared with a plan block is still that block's proof.
        if db.scalar(select(Block.id).where(Block.photo_id == photo_id)) is not None:
            continue
        photo = db.get(Photo, photo_id)
        if photo is not None:
            photos.delete_photo(db, photo)


def pull_from_jar(
    db: Session, user: User, recent: list[uuid.UUID], rng: random.Random | None = None
) -> Firefly | None:
    """A random firefly, skipping the recently shown ones while others are left."""
    everything = list_fireflies(db, user)
    if not everything:
        return None
    fresh = [f for f in everything if f.id not in recent]
    if not fresh:
        # Seen them all: allow repeats, but never the one shown last.
        fresh = [f for f in everything if not recent or f.id != recent[-1]] or everything
    return (rng or random).choice(fresh)
