import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.blocks import Rings


class ReflectionIn(BaseModel):
    mood: int | None = Field(default=None, ge=1, le=5)
    energy: int | None = Field(default=None, ge=1, le=5)
    best_part: str | None = Field(default=None, max_length=1000)
    hardest: str | None = Field(default=None, max_length=1000)
    did: str | None = Field(default=None, max_length=1000)
    learned: str | None = Field(default=None, max_length=1000)
    tomorrow: str | None = Field(default=None, max_length=1000)


class ReflectionOut(ReflectionIn):
    model_config = ConfigDict(from_attributes=True)

    day: date


class PlaybackItem(BaseModel):
    kind: str  # "block" or "firefly"
    title: str
    caption: str | None
    start_min: int | None
    media_id: uuid.UUID
    content_type: str


class PlaybackSummary(BaseModel):
    score: int
    rings: Rings
    done: int
    planned: int
    water_quarters: int
    water_goal_quarters: int


class Playback(BaseModel):
    day: date
    items: list[PlaybackItem]
    summary: PlaybackSummary
    reflection: ReflectionOut | None
