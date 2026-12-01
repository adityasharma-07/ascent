"""Day score and rings, kept free of the database so it can be tested directly.

Skipped blocks drop out of the day instead of counting as misses, so a day
where plans changed can still score 100.
"""

from dataclasses import dataclass
from typing import Literal

Ring = Literal["body", "mind", "life"]

BLOCK_POINTS = 10.0
WATER_POINTS = 10.0

RING_FOR_CATEGORY: dict[str, Ring] = {
    "gym": "body",
    "health": "body",
    "nutrition": "body",
    "rest": "body",
    "school": "mind",
    "work": "mind",
    "career": "mind",
    "social": "life",
    "life": "life",
    "admin": "life",
    "travel": "life",
    "other": "life",
}


@dataclass(frozen=True)
class BlockFact:
    category: str
    state: Literal["planned", "done", "skipped"]
    is_optional: bool = False


@dataclass(frozen=True)
class DayScore:
    score: int
    body: float
    mind: float
    life: float
    earned: float
    available: float


def ring_for(category: str) -> Ring:
    return RING_FOR_CATEGORY.get(category, "life")


def score_day(
    blocks: list[BlockFact], water_quarters: int = 0, water_goal_quarters: int = 0
) -> DayScore:
    earned: dict[Ring, float] = {"body": 0.0, "mind": 0.0, "life": 0.0}
    available: dict[Ring, float] = {"body": 0.0, "mind": 0.0, "life": 0.0}

    for block in blocks:
        if block.state == "skipped":
            continue
        if block.is_optional and block.state != "done":
            continue
        ring = ring_for(block.category)
        available[ring] += BLOCK_POINTS
        if block.state == "done":
            earned[ring] += BLOCK_POINTS

    if water_goal_quarters > 0:
        available["body"] += WATER_POINTS
        earned["body"] += (
            WATER_POINTS * min(water_quarters, water_goal_quarters) / water_goal_quarters
        )

    def ratio(e: float, a: float) -> float:
        return round(e / a, 4) if a > 0 else 0.0

    total_e, total_a = sum(earned.values()), sum(available.values())
    return DayScore(
        score=round(100 * total_e / total_a) if total_a > 0 else 0,
        body=ratio(earned["body"], available["body"]),
        mind=ratio(earned["mind"], available["mind"]),
        life=ratio(earned["life"], available["life"]),
        earned=total_e,
        available=total_a,
    )
