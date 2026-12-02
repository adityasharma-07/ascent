from datetime import date

from pydantic import BaseModel


class ProgressDay(BaseModel):
    day: date
    score: int
    done: int
    planned: int
    photos: int
    water_quarters: int


class Progress(BaseModel):
    days: list[ProgressDay]
    streak: int
    average_7: int | None
    average_30: int | None
    photos_30: int
    water_goal_quarters: int
