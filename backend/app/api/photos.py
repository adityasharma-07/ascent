import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database.session import get_db
from app.models import Photo, User
from app.services.photos import path_for

router = APIRouter(prefix="/api/photos", tags=["photos"])


@router.get("/{photo_id}")
def get_photo(
    photo_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> FileResponse:
    photo = db.get(Photo, photo_id)
    # 404 (not 403) for other people's photos, so ids can't be probed.
    if photo is None or photo.user_id != user.id or not path_for(photo).exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Photo not found")
    return FileResponse(path_for(photo), media_type=photo.content_type)
