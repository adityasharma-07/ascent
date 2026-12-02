import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Photo, User
from app.services.storage import get_storage

IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
VIDEO_TYPES = {"video/mp4": ".mp4", "video/quicktime": ".mov", "video/webm": ".webm"}


async def save_upload(
    db: Session, user: User, upload: UploadFile, allow_video: bool = False
) -> Photo:
    """Store an uploaded image (or video, where allowed) under <user_id>/ and record it."""
    settings = get_settings()
    content_type = upload.content_type or ""
    if content_type in IMAGE_TYPES:
        extension, limit = IMAGE_TYPES[content_type], settings.max_photo_bytes
    elif allow_video and content_type in VIDEO_TYPES:
        extension, limit = VIDEO_TYPES[content_type], settings.max_video_bytes
    else:
        allowed = "JPEG, PNG, WebP, MP4, MOV or WebM" if allow_video else "JPEG, PNG or WebP"
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, f"Files must be {allowed}")
    data = await upload.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE, f"File is too large ({limit // 2**20} MB max)"
        )

    photo_id = uuid.uuid4()
    key = f"{user.id}/{photo_id}{extension}"
    get_storage().put(key, data, upload.content_type)
    photo = Photo(id=photo_id, user_id=user.id, storage_key=key, content_type=upload.content_type)
    db.add(photo)
    db.flush()
    return photo


def read_photo(photo: Photo) -> bytes | None:
    return get_storage().get(photo.storage_key)


def delete_photo(db: Session, photo: Photo) -> None:
    get_storage().delete(photo.storage_key)
    db.delete(photo)
