import re
import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database.session import get_db
from app.models import Photo, User
from app.services.photos import read_photo

router = APIRouter(prefix="/api/photos", tags=["photos"])


RANGE = re.compile(r"bytes=(\d*)-(\d*)$")
CACHE = "private, max-age=31536000, immutable"


def byte_range(header: str, size: int) -> tuple[int, int] | None:
    """(first, last) byte for a single `bytes=a-b` range, or None if unusable."""
    match = RANGE.match(header.strip())
    if not match or match.groups() == ("", ""):
        return None
    first, last = match.groups()
    if first == "":  # "bytes=-500" is the last 500 bytes
        return max(size - int(last), 0), size - 1
    start = int(first)
    end = min(int(last), size - 1) if last else size - 1
    return (start, end) if start <= end else None


@router.get("/{photo_id}")
def get_photo(
    photo_id: uuid.UUID,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    range_header: str | None = Header(default=None, alias="Range"),
) -> Response:
    photo = db.get(Photo, photo_id)
    # 404 (not 403) for other people's photos, so ids can't be probed.
    data = read_photo(photo) if photo is not None and photo.user_id == user.id else None
    if data is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Photo not found")
    # A photo id never points at different bytes, so the browser can keep it.
    headers = {"Cache-Control": CACHE, "Accept-Ranges": "bytes"}
    if range_header is None:
        return Response(data, media_type=photo.content_type, headers=headers)
    # Safari only plays <video> from servers that answer byte-range requests.
    span = byte_range(range_header, len(data))
    if span is None or span[0] >= len(data):
        raise HTTPException(
            status.HTTP_416_RANGE_NOT_SATISFIABLE,
            "Invalid range",
            headers={"Content-Range": f"bytes */{len(data)}"},
        )
    first, last = span
    headers["Content-Range"] = f"bytes {first}-{last}/{len(data)}"
    return Response(
        data[first : last + 1],
        status_code=status.HTTP_206_PARTIAL_CONTENT,
        media_type=photo.content_type,
        headers=headers,
    )
