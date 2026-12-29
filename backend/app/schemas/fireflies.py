import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models import Firefly


class FireflyUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    caption: str | None = Field(default=None, max_length=2000)
    is_favorite: bool | None = None
    is_archived: bool | None = None


class MediaOut(BaseModel):
    id: uuid.UUID
    content_type: str


class FireflyOut(BaseModel):
    id: uuid.UUID
    day: date
    title: str
    caption: str | None
    is_favorite: bool
    is_archived: bool
    created_at: datetime
    photo_ids: list[uuid.UUID]
    media: list[MediaOut]

    @classmethod
    def of(cls, firefly: Firefly) -> "FireflyOut":
        return cls(
            id=firefly.id,
            day=firefly.day,
            title=firefly.title,
            caption=firefly.caption,
            is_favorite=firefly.is_favorite,
            is_archived=firefly.is_archived,
            created_at=firefly.created_at,
            photo_ids=[link.photo_id for link in firefly.photos],
            media=[
                MediaOut(id=link.photo_id, content_type=link.photo.content_type)
                for link in firefly.photos
            ],
        )
