import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.routing import Route

from app.api import (
    archive as archive_api,
)
from app.api import (
    auth,
    blocks,
    days,
    fireflies,
    health,
    photos,
    progress,
    push,
    tokens,
    tools,
)
from app.api import (
    settings as settings_api,
)
from app.core.config import get_settings
from app.core.frontend import mount_frontend
from app.mcp_server import mcp_endpoint, running
from app.services import reminders

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # The MCP app is mounted inside FastAPI, so its lifespan doesn't run on its own.
    task = asyncio.create_task(reminders.loop()) if settings.reminders_enabled else None
    try:
        async with running():
            yield
    finally:
        if task is not None:
            task.cancel()


app = FastAPI(title="Ascent API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(blocks.router)
app.include_router(days.router)
app.include_router(fireflies.router)
app.include_router(photos.router)
app.include_router(progress.router)
app.include_router(push.router)
app.include_router(archive_api.router)
app.include_router(settings_api.router)
app.include_router(tokens.router)
app.include_router(tools.router)
# Registered before the frontend's catch-all route so /mcp reaches the MCP server.
app.router.routes.append(Route("/mcp", mcp_endpoint, methods=["GET", "POST", "DELETE"]))

if settings.serve_frontend:
    mount_frontend(app, settings.frontend_dist_path)
