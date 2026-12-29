from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class ReviewIn(BaseModel):
    went_well: str | None = Field(default=None, max_length=4000)
    broke_down: str | None = Field(default=None, max_length=4000)
    adjustment: str | None = Field(default=None, max_length=4000)


class ReviewOut(ReviewIn):
    model_config = ConfigDict(from_attributes=True)

    week_start: date


class JournalEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    day: date
    mood: int | None
    energy: int | None
    best_part: str | None
    hardest: str | None
    did: str | None
    learned: str | None
    tomorrow: str | None
