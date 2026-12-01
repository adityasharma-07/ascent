import json
from contextlib import asynccontextmanager

import httpx2
import pytest
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from app.main import app
from app.mcp_server import running
from tests.conftest import TINY_JPEG, register

DAY = "2026-12-02"
pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


def new_token(client) -> str:
    return client.post("/api/tokens", json={"name": "test"}).json()["token"]


@asynccontextmanager
async def assistant(token: str):
    """An MCP client talking to the app in-process, the way Claude or Cursor would."""
    http = httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app),
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"},
    )
    transport = streamable_http_client("http://test/mcp", http_client=http)
    async with running(), http, Client(transport) as mcp:
        yield mcp


async def call(mcp, tool, **args):
    result = await mcp.call_tool(tool, args)
    assert not result.is_error, result.content
    if result.structured_content is not None:
        return result.structured_content.get("result", result.structured_content)
    text = result.content[0].text
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


async def test_rejects_requests_without_a_valid_token(client, user):
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url="http://test"
    ) as http:
        missing = await http.post("/mcp", json={})
        wrong = await http.post("/mcp", json={}, headers={"Authorization": "Bearer asc_nope"})
    assert missing.status_code == 401
    assert wrong.status_code == 401


async def test_lists_the_tools(client, user):
    async with assistant(new_token(client)) as mcp:
        names = {tool.name for tool in (await mcp.list_tools()).tools}
    assert {"get_day", "add_blocks", "replace_day", "shift_day", "pull_from_jar"} <= names
    assert not any("complete" in name for name in names), "only a photo finishes a block"


async def test_plan_a_day_and_read_it_back(client, user):
    async with assistant(new_token(client)) as mcp:
        added = await call(
            mcp,
            "add_blocks",
            day=DAY,
            blocks=[
                {"start": "09:00", "end": "10:15", "title": "Lecture", "category": "school"},
                {"start": "23:30", "end": "00:30", "title": "Study", "category": "school"},
                {
                    "start": "00:30",
                    "end": "00:45",
                    "title": "Wind down",
                    "category": "rest",
                    "needs_photo": False,
                },
            ],
        )
        day = await call(mcp, "get_day", day=DAY)

    assert [b["start"] for b in added] == ["09:00", "23:30", "00:30"]
    assert [b["title"] for b in day["blocks"]] == ["Lecture", "Study", "Wind down"]
    assert [b["needs_photo"] for b in day["blocks"]] == [True, True, False]
    # The same plan is what the app shows.
    titles = [b["title"] for b in client.get("/api/blocks", params={"day": DAY}).json()]
    assert titles == ["Lecture", "Study", "Wind down"]


async def test_replace_day_keeps_finished_blocks(client, user):
    keep = client.post(
        "/api/blocks",
        json={"day": DAY, "title": "Gym", "category": "gym", "start_min": 420, "end_min": 480},
    ).json()
    client.post(
        f"/api/blocks/{keep['id']}/complete", files={"photo": ("p.jpg", TINY_JPEG, "image/jpeg")}
    )
    client.post(
        "/api/blocks",
        json={"day": DAY, "title": "Old idea", "start_min": 600, "end_min": 660},
    )
    async with assistant(new_token(client)) as mcp:
        result = await call(
            mcp,
            "replace_day",
            day=DAY,
            blocks=[{"start": "12:00", "end": "12:30", "title": "Lunch", "category": "nutrition"}],
        )
        day = await call(mcp, "get_day", day=DAY)
    assert result["removed"] == 1
    assert [(b["title"], b["state"]) for b in day["blocks"]] == [
        ("Gym", "done"),
        ("Lunch", "planned"),
    ]


async def test_running_late_shifts_the_rest_of_the_day(client, user):
    async with assistant(new_token(client)) as mcp:
        await call(
            mcp,
            "add_blocks",
            day=DAY,
            blocks=[
                {"start": "08:00", "end": "08:30", "title": "Breakfast"},
                {"start": "10:00", "end": "11:00", "title": "Study"},
                {"start": "13:00", "end": "13:30", "title": "Lunch"},
            ],
        )
        moved = await call(mcp, "shift_day", day=DAY, minutes=90, from_time="09:00")
        day = await call(mcp, "get_day", day=DAY)
    assert [b["title"] for b in moved] == ["Study", "Lunch"]
    assert [(b["start"], b["end"]) for b in day["blocks"]] == [
        ("08:00", "08:30"),
        ("11:30", "12:30"),
        ("14:30", "15:00"),
    ]


async def test_update_skip_delete_and_water(client, user):
    async with assistant(new_token(client)) as mcp:
        [block] = await call(
            mcp, "add_blocks", day=DAY, blocks=[{"start": "15:00", "end": "16:00", "title": "Read"}]
        )
        updated = await call(
            mcp,
            "update_block",
            block_id=block["id"],
            title="Read a chapter",
            start="16:00",
            end="16:45",
        )
        skipped = await call(mcp, "skip_block", block_id=block["id"])
        water = await call(mcp, "log_water", day=DAY, quarters=3)
        bad = await mcp.call_tool("update_block", {"block_id": block["id"], "start": "17:00"})
        await call(mcp, "delete_block", block_id=block["id"])
        day = await call(mcp, "get_day", day=DAY)
    assert (updated["title"], updated["start"], updated["end"]) == (
        "Read a chapter",
        "16:00",
        "16:45",
    )
    assert skipped["state"] == "skipped"
    assert water == "0.75 of 3 bottles"
    assert bad.is_error
    assert day["blocks"] == []


async def test_fireflies_and_the_jar(client, user):
    client.post(
        "/api/fireflies",
        data={"day": DAY, "title": "Beach day", "caption": "Windy"},
        files=[("photos", ("p.jpg", TINY_JPEG, "image/jpeg"))],
    )
    async with assistant(new_token(client)) as mcp:
        listed = await call(mcp, "list_fireflies")
        pulled = await call(mcp, "pull_from_jar")
    assert listed == [{"day": DAY, "title": "Beach day", "caption": "Windy"}]
    assert pulled["title"] == "Beach day"


async def test_a_token_only_reaches_its_own_users_data(client, user):
    mine = client.post(
        "/api/blocks", json={"day": DAY, "title": "Private", "start_min": 600, "end_min": 660}
    ).json()
    client.post("/api/auth/logout")
    register(client, email="alex@example.com", name="Alex")
    async with assistant(new_token(client)) as mcp:
        day = await call(mcp, "get_day", day=DAY)
        attempt = await mcp.call_tool("delete_block", {"block_id": mine["id"]})
    assert day["blocks"] == []
    assert attempt.is_error
