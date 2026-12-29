"""Ascent as an MCP server, so a user's AI assistant can read and edit their plan.

The tools call the same service functions as the REST API, so ownership checks
live in one place. Each request carries a personal access token; the user it
belongs to is set in a context variable for the tools to read.

Completing a block is deliberately not a tool: only a photo in the app can do
that.
"""

import contextvars
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date, timedelta

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.database import session as database
from app.models import Block, BlockState, User, WaterLog
from app.services import blocks as svc
from app.services import fireflies, tokens
from app.services import settings as settings_svc
from app.services.csv_import import CATEGORIES, CUTOFF_MIN, parse_time

INSTRUCTIONS = """Ascent is the user's daily planner. Each day is a list of time blocks,
and the user finishes a block in the Ascent app by taking a photo, so you can plan,
move and skip blocks but can't mark them done. Times are the user's local clock in
24-hour HH:MM. Blocks before 04:00 count as the night before, the same day they
started. Blocks titled "Firefly ..." are small memorable moments; finished with a
photo, they go into the user's memory jar. Look at the day with get_day before
changing it, and confirm big changes like replace_day with the user first."""

server = MCPServer("Ascent", instructions=INSTRUCTIONS)
current_user_id: contextvars.ContextVar[uuid.UUID | None] = contextvars.ContextVar(
    "current_user_id", default=None
)


class NewBlock(BaseModel):
    start: str = Field(description="Start time, 24-hour HH:MM")
    end: str = Field(description="End time, 24-hour HH:MM")
    title: str = Field(min_length=1, max_length=200)
    category: str = Field(default="other", description=f"One of: {', '.join(sorted(CATEGORIES))}")
    notes: str | None = None
    is_optional: bool = Field(default=False, description="True for nice-to-haves")
    needs_photo: bool | None = Field(
        default=None, description="Leave unset to use the user's photo default"
    )


def _open() -> tuple[Session, User]:
    user_id = current_user_id.get()
    db = database.SessionLocal()
    user = db.get(User, user_id) if user_id else None
    if user is None:
        db.close()
        raise PermissionError("Not authenticated")
    return db, user


def _day(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"'{value}' isn't a date like 2026-12-01") from None


def _minutes(start: str, end: str) -> tuple[int, int]:
    start_min, end_min = parse_time(start), parse_time(end)
    if start_min is None or end_min is None:
        raise ValueError(f"Times must be HH:MM, got {start} to {end}")
    if start_min < CUTOFF_MIN:
        start_min += 1440
    if start_min >= 1440:
        end_min += 1440
    if end_min <= start_min:
        end_min += 1440
    return start_min, end_min


def _clock(minutes: int) -> str:
    m = minutes % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def _block_info(block: Block) -> dict:
    return {
        "id": str(block.id),
        "start": _clock(block.start_min),
        "end": _clock(block.end_min),
        "title": block.title,
        "category": block.category,
        "state": block.state.value,
        "needs_photo": block.needs_photo,
        "is_optional": block.is_optional,
        "notes": block.notes,
    }


def _owned_block(db: Session, user: User, block_id: str) -> Block:
    try:
        block = svc.get_block(db, user, uuid.UUID(block_id))
    except ValueError:
        block = None
    if block is None:
        raise ValueError(f"No block with id {block_id}")
    return block


def _add(db: Session, user: User, day: date, blocks: list[NewBlock]) -> list[Block]:
    added = []
    for new in blocks:
        start_min, end_min = _minutes(new.start, new.end)
        block = Block(
            user_id=user.id,
            day=day,
            title=new.title.strip(),
            category=new.category if new.category in CATEGORIES else "other",
            start_min=start_min,
            end_min=end_min,
            notes=new.notes,
            is_optional=new.is_optional,
            needs_photo=new.needs_photo
            if new.needs_photo is not None
            else svc.default_needs_photo(db, user, new.title),
            source="ai",
        )
        db.add(block)
        added.append(block)
    db.flush()
    return added


@server.tool()
def get_day(day: str) -> dict:
    """The user's plan for a day (YYYY-MM-DD): blocks, score out of 100, and water."""
    db, user = _open()
    with db:
        d = _day(day)
        blocks = svc.blocks_for_day(db, user, d)
        quarters = svc.water_quarters(db, user, d)
        goal = settings_svc.water_goal_quarters(db, user)
        score = svc.day_score(blocks, quarters, goal)
        return {
            "day": d.isoformat(),
            "score": score.score,
            "rings": {"body": score.body, "mind": score.mind, "life": score.life},
            "water_bottles": f"{quarters / 4:g} of {goal // 4}",
            "blocks": [_block_info(b) for b in blocks],
        }


@server.tool()
def get_week(end_day: str) -> list[dict]:
    """Score and blocks done for the 7 days ending on end_day, for reviewing a week."""
    db, user = _open()
    with db:
        last = _day(end_day)
        week = []
        for offset in range(6, -1, -1):
            d = last - timedelta(days=offset)
            blocks = svc.blocks_for_day(db, user, d)
            score = svc.day_score(
                blocks, svc.water_quarters(db, user, d), settings_svc.water_goal_quarters(db, user)
            )
            week.append(
                {
                    "day": d.isoformat(),
                    "score": score.score,
                    "done": sum(b.state == BlockState.done for b in blocks),
                    "planned": len(blocks),
                }
            )
        return week


@server.tool()
def add_blocks(day: str, blocks: list[NewBlock]) -> list[dict]:
    """Add blocks to a day without touching what's already planned."""
    db, user = _open()
    with db:
        added = _add(db, user, _day(day), blocks)
        db.commit()
        return [_block_info(b) for b in added]


@server.tool()
def replace_day(day: str, blocks: list[NewBlock]) -> dict:
    """Replace the day's unfinished blocks with a new plan. Finished blocks are kept."""
    db, user = _open()
    with db:
        d = _day(day)
        removed = 0
        for old in svc.blocks_for_day(db, user, d):
            if old.state != BlockState.done:
                db.delete(old)
                removed += 1
        added = _add(db, user, d, blocks)
        db.commit()
        return {"removed": removed, "added": [_block_info(b) for b in added]}


@server.tool()
def update_block(
    block_id: str,
    title: str | None = None,
    start: str | None = None,
    end: str | None = None,
    notes: str | None = None,
    is_optional: bool | None = None,
) -> dict:
    """Change a block's title, time, notes or optional flag. Give start and end together."""
    db, user = _open()
    with db:
        block = _owned_block(db, user, block_id)
        if (start is None) != (end is None):
            raise ValueError("Give both start and end to move a block")
        if start is not None and end is not None:
            block.start_min, block.end_min = _minutes(start, end)
        if title is not None:
            block.title = title.strip()
        if notes is not None:
            block.notes = notes or None
        if is_optional is not None:
            block.is_optional = is_optional
        db.commit()
        return _block_info(block)


@server.tool()
def shift_day(day: str, minutes: int, from_time: str = "04:00") -> list[dict]:
    """Move every unfinished block starting at or after from_time by `minutes` (negative
    moves earlier). Use it when the user is running late."""
    db, user = _open()
    with db:
        start_from = parse_time(from_time)
        if start_from is None:
            raise ValueError(f"from_time must be HH:MM, got {from_time}")
        if start_from < CUTOFF_MIN:
            start_from += 1440
        moved = []
        for block in svc.blocks_for_day(db, user, _day(day)):
            if block.state == BlockState.planned and block.start_min >= start_from:
                block.start_min = max(0, block.start_min + minutes)
                block.end_min = max(block.start_min + 5, block.end_min + minutes)
                moved.append(block)
        db.commit()
        return [_block_info(b) for b in moved]


@server.tool()
def skip_block(block_id: str) -> dict:
    """Skip a block. Skipped blocks don't count against the day's score."""
    db, user = _open()
    with db:
        block = _owned_block(db, user, block_id)
        if block.state == BlockState.done:
            raise ValueError("That block is already done")
        block.state = BlockState.skipped
        db.commit()
        return _block_info(block)


@server.tool()
def delete_block(block_id: str) -> str:
    """Delete a block from the plan."""
    db, user = _open()
    with db:
        block = _owned_block(db, user, block_id)
        db.delete(block)
        db.commit()
        return f"Deleted {block.title}"


@server.tool()
def log_water(day: str, quarters: int = Field(default=1, ge=1, le=12)) -> str:
    """Log water in quarter bottles."""
    db, user = _open()
    with db:
        d = _day(day)
        db.add_all(WaterLog(user_id=user.id, day=d) for _ in range(quarters))
        db.commit()
        total = svc.water_quarters(db, user, d)
        return f"{total / 4:g} of {settings_svc.water_goal_quarters(db, user) // 4} bottles"


@server.tool()
def list_fireflies(favorites_only: bool = False, limit: int = 20) -> list[dict]:
    """The user's saved memories (fireflies), newest first."""
    db, user = _open()
    with db:
        saved = fireflies.list_fireflies(db, user, favorites_only=favorites_only)[: max(limit, 1)]
        return [{"day": f.day.isoformat(), "title": f.title, "caption": f.caption} for f in saved]


@server.tool()
def pull_from_jar() -> dict | str:
    """A random memory from the user's jar, to bring back something good."""
    db, user = _open()
    with db:
        firefly = fireflies.pull_from_jar(db, user, recent=[])
        if firefly is None:
            return "The jar is empty."
        return {"day": firefly.day.isoformat(), "title": firefly.title, "caption": firefly.caption}


def _build_http_app() -> ASGIApp:
    return server.streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=True,
        json_response=True,
        # DNS-rebinding protection guards servers on localhost without auth; every
        # request here needs a bearer token, and the public host varies by deploy.
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )


class TokenAuth:
    """ASGI wrapper: resolve the bearer token to a user before any MCP handling."""

    app: ASGIApp | None = None

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        headers = dict(scope.get("headers", []))
        auth = headers.get(b"authorization", b"").decode()
        raw = auth.removeprefix("Bearer ").strip() if auth.startswith("Bearer ") else ""
        with database.SessionLocal() as db:
            user = tokens.user_for_token(db, raw) if raw else None
            user_id = user.id if user else None
        if user_id is None:
            response = JSONResponse(
                {"detail": "Missing or invalid Ascent access token"},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
            await response(scope, receive, send)
            return
        if self.app is None:
            raise RuntimeError("MCP endpoint used before running() started it")
        reset = current_user_id.set(user_id)
        try:
            await self.app(scope, receive, send)
        finally:
            current_user_id.reset(reset)


mcp_endpoint = TokenAuth()


@asynccontextmanager
async def running() -> AsyncIterator[None]:
    """Start the MCP endpoint. The SDK's session manager can only run once, so
    each app start (and each test) builds a fresh one."""
    mcp_endpoint.app = _build_http_app()
    async with server.session_manager.run():
        yield
