import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import auth, health, melodies, progress, takes
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.services.seed import seed_melodies

log = logging.getLogger("swarai")


@asynccontextmanager
async def lifespan(_: FastAPI):
    if get_settings().seed_melodies:
        with SessionLocal() as db:
            log.info("Seeded %d melodies", seed_melodies(db))
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Accounts, saved takes, streaks and practice analytics for the SwarAI music coach. "
        "Pitch detection and scoring run in the browser; this API stores and analyses results.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Timezone"],
    )
    for module in (health, auth, melodies, takes, progress):
        app.include_router(module.router, prefix="/api")

    # Serve the web app from the same origin, so no CORS setup is needed for the normal case.
    if settings.frontend_dir and Path(settings.frontend_dir).is_dir():
        app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")
    return app


app = create_app()
