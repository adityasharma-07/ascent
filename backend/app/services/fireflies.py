import random
import uuid
from datetime import date

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Block, Firefly, FireflyPhoto, Photo, User
from app.services import photos


def get_firefly(db: Session, user: User, firefly_id: uuid.UUID) -> Firefly | None:
    firefly = db.get(Firefly, firefly_id)
    return firefly if firefly is not None and firefly.user_id == user.id else None


def list_fireflies(db: Session, user: User, favorites_only: bool = False) -> list[Firefly]:
    stmt = select(Firefly).where(Firefly.user_id == user.id)
    if favorites_only:
        stmt = stmt.where(Firefly.is_favorite.is_(True))
    return list(db.scalars(stmt.order_by(Firefly.created_at.desc())))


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
