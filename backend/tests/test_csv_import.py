from datetime import date

from app.services.csv_import import parse, parse_time

HEADER = "date,start_time,end_time,title,category,notes,reminder_minutes,proof_type,is_optional"


def test_parse_time():
    assert parse_time("16:15") == 975
    assert parse_time("00:05") == 5
    assert parse_time("24:00") is None
    assert parse_time("4pm") is None


def test_basic_rows_sorted_by_time():
    result = parse(
        f"""{HEADER}
2026-11-26,18:20,19:30,Dinner,social,"Family, then dessert",5,none,false
2026-11-26,16:15,16:30,Study block,school,,5,checkin,false
"""
    )
    assert [r.title for r in result.rows] == ["Study block", "Dinner"]
    assert result.rows[1].notes == "Family, then dessert"
    assert result.rows[0].start_min == 975
    assert result.warnings == []


def test_after_midnight_rows_belong_to_the_night_before():
    result = parse(
        f"""{HEADER}
2026-11-26,23:05,00:05,Late study,school,,,,
2026-11-27,00:05,01:05,Drill set,school,,,,
"""
    )
    late, drill = result.rows
    assert late.day == date(2026, 11, 26) and (late.start_min, late.end_min) == (1385, 1445)
    assert drill.day == date(2026, 11, 26) and (drill.start_min, drill.end_min) == (1445, 1505)


def test_bad_values_are_coerced_with_warnings():
    result = parse(
        f"""{HEADER}
2026-11-26,10:00,,No end,school,,,,
2026-11-26,11:00,11:00,Same time,juggling,,,,maybe
"""
    )
    no_end, same = result.rows
    assert no_end.end_min == 630
    assert same.end_min == 675 and same.category == "other" and same.is_optional is False
    assert len(result.warnings) == 3
    assert not any(w.row_skipped for w in result.warnings)


def test_unusable_rows_are_skipped_and_reported():
    result = parse(
        f"""{HEADER}
2026-11-26,10:00,11:00,,school,,,,
not-a-date,10:00,11:00,Bad date,school,,,,
2026-11-26,ten,11:00,Bad time,school,,,,

2026-11-26,12:00,13:00,Lunch,nutrition,,,,
"""
    )
    assert [r.title for r in result.rows] == ["Lunch"]
    assert sum(w.row_skipped for w in result.warnings) == 3


def test_header_is_case_and_bom_tolerant():
    result = parse("﻿DATE,Start_Time,end_time,Title\n2026-11-26,09:00,10:00,Run\n")
    assert result.rows[0].title == "Run"


def test_plan_pasted_from_an_ai_chat():
    pasted = f"""Here's your plan for tomorrow:

```csv
{HEADER}
2026-11-26,09:00,10:00,Lecture,school,,,,
2026-11-26,10:15,11:00,Gym,gym,Legs,,,
```

Let me know if you want to move anything!"""
    result = parse(pasted)
    assert [r.title for r in result.rows] == ["Lecture", "Gym"]
    assert result.warnings == []


def test_warning_line_numbers_count_from_the_original_text():
    pasted = f"""Sure!
```
{HEADER}

2026-11-26,ten,11:00,Bad time,school,,,,
```"""
    result = parse(pasted)
    assert [(w.line, w.row_skipped) for w in result.warnings] == [(5, True)]


def test_proof_type_marks_photo_optional_rows():
    result = parse(
        f"""{HEADER}
2026-11-26,08:00,08:30,Commute,travel,,,none,false
2026-11-26,08:30,09:00,Breakfast,nutrition,,,optional_photo,false
2026-11-26,09:00,10:00,Study,school,,,checkin,false
2026-11-26,10:00,10:30,Firefly: arcade,social,,,media,true
2026-11-26,11:00,11:30,Mystery,other,,,selfie,false
"""
    )
    assert [r.photo_optional for r in result.rows] == [True, True, False, False, False]
    assert [w.message for w in result.warnings] == [
        "'Mystery': unknown proof_type 'selfie', asking for a photo."
    ]
