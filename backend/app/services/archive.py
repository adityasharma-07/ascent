"""Export everything a user has as a zip (archive.json plus the media files) and
add it back later without touching what is already there."""

import json
import tempfile
import uuid
import zipfile
from collections import Counter
from typing import IO

from fastapi import HTTPException, status
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Block,
    BlockState,
    Capture,
    Firefly,
    FireflyPhoto,
    Photo,
    Reflection,
    User,
    WaterLog,
)
from app.models.review import WeeklyReview
from app.schemas.archive import (
    Archive,
    ArchiveBlock,
    ArchiveCapture,
    ArchiveFirefly,
    ArchiveMedia,
    ArchiveReflection,
    ArchiveReview,
    ArchiveWater,
    RestoreResult,
)
from app.services.photos import IMAGE_TYPES, VIDEO_TYPES
from app.services.storage import get_storage

MANIFEST = "archive.json"
MAX_ARCHIVE_BYTES = 300 * 1024 * 1024
MEDIA_TYPES = IMAGE_TYPES | VIDEO_TYPES


def build(db: Session, user: User) -> Archive:
    photos = {p.id: p for p in db.scalars(select(Photo).where(Photo.user_id == user.id))}
    water = db.execute(
        select(WaterLog.day, func.count()).where(WaterLog.user_id == user.id).group_by(WaterLog.day)
    ).all()
    blocks = list(db.scalars(select(Block).where(Block.user_id == user.id)))
    fireflies = list(db.scalars(select(Firefly).where(Firefly.user_id == user.id)))

    used: set[uuid.UUID] = {b.photo_id for b in blocks if b.photo_id}
    for f in fireflies:
        used.update(link.photo_id for link in f.photos)
    media = [
        ArchiveMedia(
            id=pid,
            content_type=photos[pid].content_type,
            file=f"media/{pid}{MEDIA_TYPES[photos[pid].content_type]}",
        )
        for pid in sorted(used, key=str)
        if pid in photos and photos[pid].content_type in MEDIA_TYPES
    ]
    return Archive(
        blocks=[
            ArchiveBlock(
                day=b.day,
                title=b.title,
                category=b.category,
                start_min=b.start_min,
                end_min=b.end_min,
                notes=b.notes,
                is_optional=b.is_optional,
                needs_photo=b.needs_photo,
                state=b.state.value,
                photo_id=b.photo_id,
                completed_at=b.completed_at,
                source=b.source,
            )
            for b in blocks
        ],
        water=[ArchiveWater(day=d, quarters=n) for d, n in water],
        reflections=[
            ArchiveReflection.model_validate(r, from_attributes=True)
            for r in db.scalars(select(Reflection).where(Reflection.user_id == user.id))
        ],
        reviews=[
            ArchiveReview.model_validate(r, from_attributes=True)
            for r in db.scalars(select(WeeklyReview).where(WeeklyReview.user_id == user.id))
        ],
        fireflies=[
            ArchiveFirefly(
                day=f.day,
                title=f.title,
                caption=f.caption,
                is_favorite=f.is_favorite,
                is_archived=f.is_archived,
                photo_ids=[link.photo_id for link in f.photos],
            )
            for f in fireflies
        ],
        captures=[
            ArchiveCapture(text=c.text)
            for c in db.scalars(select(Capture).where(Capture.user_id == user.id))
        ],
        media=media,
    )


def write_zip(db: Session, user: User) -> IO[bytes]:
    """The archive as a zip in a spooled temp file, positioned at the start."""
    archive = build(db, user)
    out = tempfile.SpooledTemporaryFile(max_size=32 * 1024 * 1024)  # noqa: SIM115
    storage = get_storage()
    photos = {p.id: p for p in db.scalars(select(Photo).where(Photo.user_id == user.id))}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(MANIFEST, archive.model_dump_json(indent=2))
        for item in archive.media:
            data = storage.get(photos[item.id].storage_key)
            if data is not None:
                zf.writestr(item.file, data)
    out.seek(0)
    return out


def _bad(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail)


def read_manifest(zf: zipfile.ZipFile) -> Archive:
    if sum(i.file_size for i in zf.infolist()) > MAX_ARCHIVE_BYTES:
        raise _bad("This archive is too large to restore")
    try:
        raw = zf.read(MANIFEST)
        return Archive.model_validate(json.loads(raw))
    except (KeyError, ValueError, ValidationError) as e:
        raise _bad("This doesn't look like an Ascent archive") from e


def restore(db: Session, user: User, upload: IO[bytes]) -> RestoreResult:
    try:
        zf = zipfile.ZipFile(upload)
    except zipfile.BadZipFile as e:
        raise _bad("That file isn't a zip") from e
    with zf:
        archive = read_manifest(zf)
        added: Counter[str] = Counter()
        skipped: Counter[str] = Counter()
        names = set(zf.namelist())

        # Media first, stored once even when a block and a firefly share it. Files
        # are looked up by the names the manifest lists, never written by path.
        new_photo: dict[uuid.UUID, uuid.UUID] = {}
        storage = get_storage()

        def photo_for(old: uuid.UUID) -> uuid.UUID | None:
            if old in new_photo:
                return new_photo[old]
            item = next((m for m in archive.media if m.id == old), None)
            if item is None or item.file not in names or item.content_type not in MEDIA_TYPES:
                return None
            new_id = uuid.uuid4()
            key = f"{user.id}/{new_id}{MEDIA_TYPES[item.content_type]}"
            storage.put(key, zf.read(item.file), item.content_type)
            db.add(
                Photo(id=new_id, user_id=user.id, storage_key=key, content_type=item.content_type)
            )
            db.flush()
            new_photo[old] = new_id
            added["photos"] += 1
            return new_id

        db.flush()
        have_blocks = {
            (b.day, b.title, b.start_min)
            for b in db.scalars(select(Block).where(Block.user_id == user.id))
        }
        for b in archive.blocks:
            if (b.day, b.title, b.start_min) in have_blocks:
                skipped["blocks"] += 1
                continue
            try:
                state = BlockState(b.state)
            except ValueError:
                state = BlockState.planned
            db.add(
                Block(
                    user_id=user.id,
                    day=b.day,
                    title=b.title,
                    category=b.category,
                    start_min=b.start_min,
                    end_min=b.end_min,
                    notes=b.notes,
                    is_optional=b.is_optional,
                    needs_photo=b.needs_photo,
                    state=state,
                    photo_id=photo_for(b.photo_id) if b.photo_id else None,
                    completed_at=b.completed_at,
                    source=b.source,
                )
            )
            added["blocks"] += 1

        have_water = dict(
            db.execute(
                select(WaterLog.day, func.count())
                .where(WaterLog.user_id == user.id)
                .group_by(WaterLog.day)
            ).all()
        )
        for w in archive.water:
            missing = w.quarters - have_water.get(w.day, 0)
            if missing <= 0:
                skipped["water_days"] += 1
                continue
            db.add_all(WaterLog(user_id=user.id, day=w.day) for _ in range(missing))
            added["water_days"] += 1

        have_days = set(db.scalars(select(Reflection.day).where(Reflection.user_id == user.id)))
        for r in archive.reflections:
            if r.day in have_days:
                skipped["reflections"] += 1
                continue
            db.add(Reflection(user_id=user.id, **r.model_dump()))
            added["reflections"] += 1

        have_weeks = set(
            db.scalars(select(WeeklyReview.week_start).where(WeeklyReview.user_id == user.id))
        )
        for r in archive.reviews:
            if r.week_start in have_weeks:
                skipped["reviews"] += 1
                continue
            db.add(WeeklyReview(user_id=user.id, **r.model_dump()))
            added["reviews"] += 1

        have_fireflies = {
            (f.day, f.title) for f in db.scalars(select(Firefly).where(Firefly.user_id == user.id))
        }
        for f in archive.fireflies:
            if (f.day, f.title) in have_fireflies:
                skipped["fireflies"] += 1
                continue
            firefly = Firefly(
                user_id=user.id,
                day=f.day,
                title=f.title,
                caption=f.caption,
                is_favorite=f.is_favorite,
                is_archived=f.is_archived,
            )
            ids = [photo_for(old) for old in f.photo_ids]
            for index, pid in enumerate(i for i in ids if i is not None):
                firefly.photos.append(FireflyPhoto(photo_id=pid, sort_index=index))
            if not firefly.photos:
                skipped["fireflies"] += 1
                continue
            db.add(firefly)
            added["fireflies"] += 1

        have_captures = set(db.scalars(select(Capture.text).where(Capture.user_id == user.id)))
        for c in archive.captures:
            if c.text in have_captures:
                skipped["captures"] += 1
                continue
            db.add(Capture(user_id=user.id, text=c.text))
            added["captures"] += 1

    return RestoreResult(added=dict(added), skipped=dict(skipped))
