import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Photo, User
from app.services.storage import get_storage

ALLOWED_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


async def save_upload(db: Session, user: User, upload: UploadFile) -> Photo:
    """Store an uploaded image under <user_id>/ and record it."""
    settings = get_settings()
    extension = ALLOWED_TYPES.get(upload.content_type or "")
    if extension is None:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Photos must be JPEG, PNG or WebP"
        )
    data = await upload.read(settings.max_photo_bytes + 1)
    if len(data) > settings.max_photo_bytes:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "Photo is too large (10 MB max)")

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
