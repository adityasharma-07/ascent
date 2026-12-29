"""Day-level reads built on the block and firefly services: playback and reflections."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import BlockState, Firefly, Photo, Reflection, User
from app.schemas.blocks import Rings
from app.schemas.days import Playback, PlaybackItem, PlaybackSummary, ReflectionIn, ReflectionOut
from app.services import blocks as svc
from app.services import settings as settings_svc


def get_reflection(db: Session, user: User, day: date) -> Reflection | None:
    return db.scalar(select(Reflection).where(Reflection.user_id == user.id, Reflection.day == day))


def save_reflection(db: Session, user: User, day: date, body: ReflectionIn) -> Reflection:
    reflection = get_reflection(db, user, day) or Reflection(user_id=user.id, day=day)
    for field, value in body.model_dump().items():
        setattr(reflection, field, value.strip() or None if isinstance(value, str) else value)
    db.add(reflection)
    db.flush()
    return reflection


def playback(db: Session, user: User, day: date) -> Playback:
    """The day's photos in order: finished blocks by start time, then fireflies
    saved that day. Fireflies made from a block are skipped, since that block's
    photo is already in the sequence."""
    blocks = svc.blocks_for_day(db, user, day)
    photo_types = dict(
        db.execute(select(Photo.id, Photo.content_type).where(Photo.user_id == user.id)).all()
    )
    items = [
        PlaybackItem(
            kind="block",
            title=b.title,
            caption=b.notes,
            start_min=b.start_min,
            media_id=b.photo_id,
            content_type=photo_types.get(b.photo_id, "image/jpeg"),
        )
        for b in blocks
        if b.state == BlockState.done and b.photo_id is not None
    ]
    standalone = db.scalars(
        select(Firefly)
        .where(Firefly.user_id == user.id, Firefly.day == day, Firefly.block_id.is_(None))
        .order_by(Firefly.created_at)
    )
    for firefly in standalone:
        for link in firefly.photos:
            items.append(
                PlaybackItem(
                    kind="firefly",
                    title=firefly.title,
                    caption=firefly.caption,
                    start_min=None,
                    media_id=link.photo_id,
                    content_type=photo_types.get(link.photo_id, "image/jpeg"),
                )
            )

    quarters = svc.water_quarters(db, user, day)
    goal = settings_svc.water_goal_quarters(db, user)
    score = svc.day_score(blocks, quarters, goal)
    reflection = get_reflection(db, user, day)
    return Playback(
        day=day,
        items=items,
        summary=PlaybackSummary(
            score=score.score,
            rings=Rings(body=score.body, mind=score.mind, life=score.life),
            done=sum(b.state == BlockState.done for b in blocks),
            planned=sum(b.state != BlockState.skipped for b in blocks),
            water_quarters=quarters,
            water_goal_quarters=goal,
        ),
        reflection=ReflectionOut.model_validate(reflection) if reflection else None,
    )
