import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field

VERSION = 1


class ArchiveMedia(BaseModel):
    id: uuid.UUID
    content_type: str = Field(max_length=50)
    file: str = Field(max_length=200)


class ArchiveBlock(BaseModel):
    day: date
    title: str = Field(max_length=200)
    category: str = Field(default="other", max_length=30)
    start_min: int
    end_min: int
    notes: str | None = None
    is_optional: bool = False
    needs_photo: bool = True
    state: str = "planned"
    photo_id: uuid.UUID | None = None
    completed_at: datetime | None = None
    source: str = "manual"


class ArchiveWater(BaseModel):
    day: date
    quarters: int = Field(ge=0, le=100)


class ArchiveReflection(BaseModel):
    day: date
    mood: int | None = None
    energy: int | None = None
    best_part: str | None = None
    hardest: str | None = None
    did: str | None = None
    learned: str | None = None
    tomorrow: str | None = None


class ArchiveReview(BaseModel):
    week_start: date
    went_well: str | None = None
    broke_down: str | None = None
    adjustment: str | None = None


class ArchiveFirefly(BaseModel):
    day: date
    title: str = Field(max_length=120)
    caption: str | None = None
    is_favorite: bool = False
    is_archived: bool = False
    photo_ids: list[uuid.UUID] = []


class ArchiveCapture(BaseModel):
    text: str = Field(max_length=500)


class Archive(BaseModel):
    version: int = VERSION
    blocks: list[ArchiveBlock] = []
    water: list[ArchiveWater] = []
    reflections: list[ArchiveReflection] = []
    reviews: list[ArchiveReview] = []
    fireflies: list[ArchiveFirefly] = []
    captures: list[ArchiveCapture] = []
    media: list[ArchiveMedia] = []


class RestoreResult(BaseModel):
    """What was added. Anything that already existed is left alone and counted as skipped."""

    added: dict[str, int]
    skipped: dict[str, int]
