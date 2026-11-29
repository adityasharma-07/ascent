import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database.session import get_db
from app.models import Photo, User
from app.services.photos import read_photo

router = APIRouter(prefix="/api/photos", tags=["photos"])


@router.get("/{photo_id}")
def get_photo(
    photo_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> Response:
    photo = db.get(Photo, photo_id)
    # 404 (not 403) for other people's photos, so ids can't be probed.
    data = read_photo(photo) if photo is not None and photo.user_id == user.id else None
    if data is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Photo not found")
    # A photo id never points at different bytes, so the browser can keep it.
    return Response(
        data,
        media_type=photo.content_type,
        headers={"Cache-Control": "private, max-age=31536000, immutable"},
    )
