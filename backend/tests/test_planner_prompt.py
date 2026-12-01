import re

from app.core.config import REPO_ROOT
from app.services.csv_import import CATEGORIES, PROOF_TYPES, parse

# Shipped with the frontend so users can copy or download it.
PROMPT = (REPO_ROOT / "frontend" / "public" / "ascent-planner-prompt.md").read_text()


def fenced_block_after(heading: str) -> str:
    section = PROMPT.split(heading, 1)[1]
    return re.search(r"```(?:csv|text)\n(.*?)```", section, re.DOTALL).group(1)


def test_example_csv_in_the_prompt_imports_without_warnings():
    result = parse(fenced_block_after("## Example CSV"))
    assert len(result.rows) == 7
    assert result.warnings == []
    late = [row for row in result.rows if row.start_min >= 1440]
    assert {row.day.isoformat() for row in late} == {"2026-11-30"}


def test_categories_and_proof_types_in_the_prompt_are_accepted():
    categories = fenced_block_after("**category**").split()
    proof_types = fenced_block_after("**proof_type**").split()
    assert set(categories) <= CATEGORIES
    assert set(proof_types) <= PROOF_TYPES
