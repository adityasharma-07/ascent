from datetime import date
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator

Minute = Field(ge=0, le=1439)


class SettingsIn(BaseModel):
    bottles: int = Field(default=3, ge=1, le=8)
    timezone: str = Field(default="UTC", max_length=64)
    wake_min: int = Minute
    bed_min: int = Minute
    block_reminders: bool = True
    water_reminders: bool = True
    planning_reminder: bool = True
    planning_min: int = Minute
    lead_min: int = Field(default=5, ge=0, le=60)
    ambient_fireflies: bool = True
    rough_day_offer: bool = True
    vacation_until: date | None = None

    @field_validator("timezone")
    @classmethod
    def known_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as e:
            raise ValueError("Unknown timezone") from e
        return value


class SettingsOut(SettingsIn):
    model_config = ConfigDict(from_attributes=True)


# What a user who never opened Settings gets.
DEFAULTS = SettingsIn(wake_min=450, bed_min=1380, planning_min=1290)
