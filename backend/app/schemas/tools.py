import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CaptureIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class CaptureOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    text: str
    created_at: datetime


class TimerIn(BaseModel):
    kind: Literal["nap", "shower", "scroll"]
    minutes: int = Field(ge=1, le=180)


class TimerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: str
    minutes: int
    started_at: datetime
    ends_at: datetime


class RecoveryIn(BaseModel):
    steps_done: int = Field(ge=0, le=20)


class ShiftIn(BaseModel):
    minutes: int = Field(ge=-720, le=720)
    from_min: int = Field(ge=0, le=1440 + 360)


class ShiftOut(BaseModel):
    moved: int
    day: date
