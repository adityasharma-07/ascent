from app.scoring import BlockFact, score_day
from app.scoring.engine import ring_for


def test_empty_day_scores_zero():
    result = score_day([])
    assert result.score == 0
    assert (result.body, result.mind, result.life) == (0, 0, 0)


def test_done_over_available():
    blocks = [
        BlockFact("school", "done"),
        BlockFact("school", "planned"),
        BlockFact("gym", "done"),
        BlockFact("social", "planned"),
    ]
    result = score_day(blocks)
    assert result.score == 50
    assert result.mind == 0.5
    assert result.body == 1.0
    assert result.life == 0.0


def test_skipped_blocks_leave_the_day_entirely():
    result = score_day([BlockFact("school", "done"), BlockFact("school", "skipped")])
    assert result.score == 100
    assert result.available == 10


def test_optional_counts_only_when_done():
    planned = score_day([BlockFact("work", "done"), BlockFact("work", "planned", is_optional=True)])
    assert planned.score == 100
    done = score_day([BlockFact("work", "done"), BlockFact("work", "done", is_optional=True)])
    assert done.available == 20 and done.score == 100


def test_water_is_one_proportional_unit_in_body():
    result = score_day([BlockFact("school", "done")], water_quarters=6, water_goal_quarters=12)
    assert result.available == 20
    assert result.earned == 15
    assert result.score == 75
    assert result.body == 0.5


def test_water_over_goal_is_capped():
    result = score_day([], water_quarters=20, water_goal_quarters=12)
    assert result.score == 100


def test_unknown_category_falls_into_life():
    assert ring_for("knitting") == "life"


def test_every_block_category_has_a_ring():
    from typing import get_args

    from app.schemas.blocks import Category
    from app.scoring.engine import RING_FOR_CATEGORY

    assert set(get_args(Category)) == set(RING_FOR_CATEGORY)
    assert ring_for("career") == "mind" and ring_for("rest") == "body"
