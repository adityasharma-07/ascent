from datetime import date, timedelta

from app.schemas.progress import ProgressDay
from app.services.progress import average, streak
from tests.conftest import TINY_JPEG, register

END = date(2026, 12, 10)


def day(offset: int, done: int, planned: int = 2, score: int = 50) -> ProgressDay:
    return ProgressDay(
        day=END - timedelta(days=offset),
        score=score,
        done=done,
        planned=planned,
        photos=0,
        water_quarters=0,
    )


def test_streak_counts_back_from_today():
    days = [day(3, 0), day(2, 1), day(1, 2), day(0, 1)]
    assert streak(days) == 3


def test_an_unfinished_today_does_not_break_the_streak():
    assert streak([day(2, 1), day(1, 1), day(0, 0)]) == 2
    assert streak([day(1, 0), day(0, 0)]) == 0


def test_average_skips_days_with_nothing_planned():
    assert average([day(1, 1, score=80), day(0, 1, score=60)]) == 70
    assert average([]) is None


def test_progress_endpoint(client, user):
    def block(d: date, title: str, photo: bool):
        b = client.post(
            "/api/blocks",
            json={
                "day": d.isoformat(),
                "title": title,
                "start_min": 600,
                "end_min": 660,
                "needs_photo": photo,
            },
        ).json()
        files = {"photo": ("p.jpg", TINY_JPEG, "image/jpeg")} if photo else None
        client.post(f"/api/blocks/{b['id']}/complete", files=files)

    yesterday = END - timedelta(days=1)
    block(yesterday, "Study", photo=True)
    block(END, "Gym", photo=False)
    client.post(
        "/api/blocks",
        json={"day": END.isoformat(), "title": "Read", "start_min": 700, "end_min": 730},
    )
    client.post(f"/api/days/{END.isoformat()}/water")

    data = client.get("/api/progress", params={"end": END.isoformat()}).json()
    assert len(data["days"]) == 30
    assert data["days"][-1]["day"] == END.isoformat()
    assert data["streak"] == 2
    assert data["photos_30"] == 1
    assert data["days"][-1]["done"] == 1 and data["days"][-1]["planned"] == 2
    assert data["days"][-1]["water_quarters"] == 1
    assert data["average_7"] == round((data["days"][-1]["score"] + data["days"][-2]["score"]) / 2)


def test_progress_is_private(client, user):
    client.post(
        "/api/blocks",
        json={"day": END.isoformat(), "title": "Mine", "start_min": 600, "end_min": 660},
    )
    client.post("/api/auth/logout")
    register(client, email="alex@example.com", name="Alex")
    data = client.get("/api/progress", params={"end": END.isoformat()}).json()
    assert data["average_30"] is None
    assert all(d["planned"] == 0 for d in data["days"])
