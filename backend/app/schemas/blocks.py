import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Category = Literal[
    "school",
    "work",
    "career",
    "gym",
    "health",
    "nutrition",
    "rest",
    "social",
    "life",
    "admin",
    "travel",
    "other",
]

# Minutes may run past midnight (up to 06:00 the next morning).
MAX_MINUTE = 1440 + 360


class BlockCreate(BaseModel):
    day: date
    title: str = Field(min_length=1, max_length=200)
    category: Category = "other"
    start_min: int = Field(ge=0, le=MAX_MINUTE)
    end_min: int = Field(ge=0, le=MAX_MINUTE)
    notes: str | None = Field(default=None, max_length=2000)
    is_optional: bool = False
    needs_photo: bool | None = None  # None = default (photo unless opted out)

    @model_validator(mode="after")
    def end_after_start(self) -> "BlockCreate":
        if self.end_min <= self.start_min:
            raise ValueError("end_min must be after start_min")
        return self


class BlockUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    category: Category | None = None
    start_min: int | None = Field(default=None, ge=0, le=MAX_MINUTE)
    end_min: int | None = Field(default=None, ge=0, le=MAX_MINUTE)
    notes: str | None = Field(default=None, max_length=2000)
    is_optional: bool | None = None
    needs_photo: bool | None = None
    remember_photo_choice: bool = True


class BlockOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    day: date
    title: str
    category: str
    start_min: int
    end_min: int
    notes: str | None
    is_optional: bool
    needs_photo: bool
    state: str
    photo_id: uuid.UUID | None
    completed_at: datetime | None
    source: str


class Rings(BaseModel):
    body: float
    mind: float
    life: float


class DaySummary(BaseModel):
    day: date
    score: int
    rings: Rings
    water_quarters: int
    water_goal_quarters: int
    recovered: bool = False
    blocks: list[BlockOut]


class ImportWarning(BaseModel):
    line: int
    message: str
    row_skipped: bool


class ImportResult(BaseModel):
    imported: int
    days: list[date]
    warnings: list[ImportWarning]
