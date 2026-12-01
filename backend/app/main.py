from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, blocks, days, fireflies, health, photos, tokens
from app.core.config import get_settings
from app.core.frontend import mount_frontend

settings = get_settings()

app = FastAPI(title="Ascent API", version="0.1.0")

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
app.include_router(tokens.router)

if settings.serve_frontend:
    mount_frontend(app, settings.frontend_dist_path)
