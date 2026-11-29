import random
import uuid
from datetime import date

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Firefly, FireflyPhoto, Photo, User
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
        photo = await photos.save_upload(db, user, upload)
        firefly.photos.append(FireflyPhoto(photo_id=photo.id, sort_index=index))
    return firefly


def delete_firefly(db: Session, firefly: Firefly) -> None:
    photo_ids = [link.photo_id for link in firefly.photos]
    db.delete(firefly)
    db.flush()
    for photo_id in photo_ids:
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
