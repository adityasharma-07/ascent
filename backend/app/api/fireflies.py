import uuid
from datetime import date

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database.session import get_db
from app.models import Firefly, User
from app.schemas.fireflies import FireflyOut, FireflyUpdate
from app.services import fireflies as svc

router = APIRouter(prefix="/api/fireflies", tags=["fireflies"])

MAX_PHOTOS = 10


def _owned(db: Session, user: User, firefly_id: uuid.UUID) -> Firefly:
    firefly = svc.get_firefly(db, user, firefly_id)
    if firefly is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Firefly not found")
    return firefly


@router.get("", response_model=list[FireflyOut])
def list_fireflies(
    favorites: bool = False,
    archived: bool = False,
    q: str | None = Query(default=None, max_length=100),
    year: int | None = Query(default=None, ge=1970, le=2200),
    month: int | None = Query(default=None, ge=1, le=12),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> list[FireflyOut]:
    found = svc.list_fireflies(
        db,
        user,
        favorites_only=favorites,
        include_archived=archived,
        query=q,
        year=year,
        month=month,
    )
    return [FireflyOut.of(f) for f in found]


@router.post("", response_model=FireflyOut, status_code=status.HTTP_201_CREATED)
async def create_firefly(
    day: date = Form(...),
    title: str = Form(..., min_length=1, max_length=120),
    caption: str | None = Form(default=None, max_length=2000),
    photos: list[UploadFile] = File(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> FireflyOut:
    if not 1 <= len(photos) <= MAX_PHOTOS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"Add between 1 and {MAX_PHOTOS} photos"
        )
    firefly = await svc.create_firefly(db, user, day, title, caption, photos)
    db.commit()
    return FireflyOut.of(firefly)


@router.get("/jar", response_model=FireflyOut, responses={204: {"description": "The jar is empty"}})
def pull_from_jar(
    recent: list[uuid.UUID] = Query(default=[]),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> FireflyOut | Response:
    firefly = svc.pull_from_jar(db, user, recent)
    if firefly is None:
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    return FireflyOut.of(firefly)


@router.get("/on-this-day", response_model=list[FireflyOut])
def on_this_day(
    day: date, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> list[FireflyOut]:
    return [FireflyOut.of(f) for f in svc.on_this_day(db, user, day)]


@router.get(
    "/rough-day", response_model=FireflyOut, responses={204: {"description": "No offer today"}}
)
def rough_day(
    day: date, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> FireflyOut | Response:
    firefly = svc.rough_day_offer(db, user, day)
    if firefly is None:
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    return FireflyOut.of(firefly)


@router.get("/{firefly_id}", response_model=FireflyOut)
def get_firefly(
    firefly_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> FireflyOut:
    return FireflyOut.of(_owned(db, user, firefly_id))


@router.patch("/{firefly_id}", response_model=FireflyOut)
def update_firefly(
    firefly_id: uuid.UUID,
    body: FireflyUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> FireflyOut:
    firefly = _owned(db, user, firefly_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(firefly, field, value)
    db.commit()
    return FireflyOut.of(firefly)


@router.delete("/{firefly_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_firefly(
    firefly_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> None:
    svc.delete_firefly(db, _owned(db, user, firefly_id))
    db.commit()
