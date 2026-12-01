"""Parse a day-plan CSV (the format the planning prompt asks assistants to produce).

Bad values are coerced with a warning; a row is only skipped when it has no
usable date, start time or title.

A row starting before 4am on a later day is treated as part of the previous
night, so a 00:05 block on the 27th lands on the 26th at minute 1445.
"""

import csv
import io
from dataclasses import dataclass, field
from datetime import date, timedelta

from app.scoring.engine import RING_FOR_CATEGORY

CUTOFF_MIN = 4 * 60
DEFAULT_LENGTH_MIN = 30
CATEGORIES = set(RING_FOR_CATEGORY)
# proof_type values from the planner prompt. Only these two mean "no photo
# needed"; checkin, photo and media keep the app's photo-by-default rule.
PHOTO_OPTIONAL = {"none", "optional_photo"}
PROOF_TYPES = PHOTO_OPTIONAL | {"checkin", "photo", "media"}
TRUE_WORDS = {"true", "yes", "y", "1"}
FALSE_WORDS = {"false", "no", "n", "0", ""}


@dataclass
class Row:
    line: int
    day: date
    start_min: int
    end_min: int
    title: str
    category: str
    notes: str | None
    is_optional: bool
    photo_optional: bool = False


@dataclass
class Warning:
    line: int
    message: str
    row_skipped: bool = False


@dataclass
class ParseResult:
    rows: list[Row] = field(default_factory=list)
    warnings: list[Warning] = field(default_factory=list)


def parse_time(text: str) -> int | None:
    """'16:15' -> 975. Returns None if it isn't HH:MM."""
    parts = text.strip().split(":")
    if len(parts) != 2 or not all(p.isdigit() for p in parts):
        return None
    hours, minutes = int(parts[0]), int(parts[1])
    if not (0 <= hours <= 23 and 0 <= minutes <= 59):
        return None
    return hours * 60 + minutes


def extract_table(text: str) -> tuple[str, int]:
    """The CSV inside `text` and the line its header is on.

    Plans pasted from an AI chat come wrapped in prose and ``` fences, so this
    starts at the header row and stops at the next fence.
    """
    lines = text.lstrip("\ufeff").splitlines()
    start = next((i for i, line in enumerate(lines) if "start_time" in line.lower()), 0)
    end = next(
        (i for i in range(start + 1, len(lines)) if lines[i].strip().startswith("```")),
        len(lines),
    )
    return "\n".join(lines[start:end]), start


def parse(text: str) -> ParseResult:
    result = ParseResult()
    table, header_offset = extract_table(text)
    reader = csv.DictReader(io.StringIO(table))
    if reader.fieldnames is None:
        result.warnings.append(Warning(1, "The file is empty.", row_skipped=True))
        return result
    reader.fieldnames = [name.strip().lower() for name in reader.fieldnames]

    raw_rows: list[tuple[int, date, int, dict[str, str]]] = []
    for record in reader:
        index = reader.line_num + header_offset
        values = {k: (v or "").strip() for k, v in record.items() if k}
        if not any(values.values()):
            continue
        title = values.get("title", "")
        if not title:
            result.warnings.append(Warning(index, "Missing title (row skipped)", row_skipped=True))
            continue
        try:
            day = date.fromisoformat(values.get("date", ""))
        except ValueError:
            result.warnings.append(
                Warning(index, f"'{title}': date isn't YYYY-MM-DD (row skipped)", row_skipped=True)
            )
            continue
        start = parse_time(values.get("start_time", ""))
        if start is None:
            result.warnings.append(
                Warning(index, f"'{title}': start time isn't HH:MM (row skipped)", row_skipped=True)
            )
            continue
        raw_rows.append((index, day, start, values))

    if not raw_rows:
        return result
    first_day = min(day for _, day, _, _ in raw_rows)

    for line, day, start, values in raw_rows:
        title = values["title"]
        # An early-morning row on a later day belongs to the night before.
        if day > first_day and start < CUTOFF_MIN:
            day -= timedelta(days=1)
            start += 1440

        end_text = values.get("end_time", "")
        end = parse_time(end_text) if end_text else None
        if end is None:
            if end_text:
                result.warnings.append(
                    Warning(line, f"'{title}': end time isn't HH:MM, using 30 minutes.")
                )
            end = start + DEFAULT_LENGTH_MIN
        else:
            if start >= 1440:
                end += 1440  # the whole row is after midnight
            if end < start:
                end += 1440  # the row crosses midnight (e.g. 23:05 -> 00:05)
            if end == start:
                result.warnings.append(
                    Warning(line, f"'{title}': end equals start, using 15 minutes.")
                )
                end = start + 15

        category = values.get("category", "").lower() or "other"
        if category not in CATEGORIES:
            result.warnings.append(
                Warning(line, f"'{title}': unknown category '{category}', using other.")
            )
            category = "other"

        proof = values.get("proof_type", "").lower()
        if proof and proof not in PROOF_TYPES:
            result.warnings.append(
                Warning(line, f"'{title}': unknown proof_type '{proof}', asking for a photo.")
            )

        optional_text = values.get("is_optional", "").lower()
        if optional_text not in TRUE_WORDS | FALSE_WORDS:
            result.warnings.append(
                Warning(
                    line,
                    f"'{title}': is_optional '{optional_text}' isn't true/false, using false.",
                )
            )
        result.rows.append(
            Row(
                line=line,
                day=day,
                start_min=start,
                end_min=end,
                title=title[:200],
                category=category,
                notes=values.get("notes") or None,
                is_optional=optional_text in TRUE_WORDS,
                photo_optional=proof in PHOTO_OPTIONAL,
            )
        )
    result.rows.sort(key=lambda r: (r.day, r.start_min))
    return result
