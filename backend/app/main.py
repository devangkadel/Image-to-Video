import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health, videos
from app.config import Settings, get_settings
from app.db import make_engine, make_session_factory, run_migrations
from app.pipeline.encoder import select_format
from app.services.jobs import JobRunner
from app.storage.local import LocalStorage

log = logging.getLogger("img2vid")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        run_migrations(settings.database_url)
        engine = make_engine(settings.database_url)
        app.state.settings = settings
        app.state.session_factory = make_session_factory(engine)
        app.state.storage = LocalStorage(settings.storage_dir)
        app.state.video_format = select_format(settings.force_webm)
        log.info(
            "Video format: %s/%s", app.state.video_format.codec, app.state.video_format.container
        )
        app.state.runner = JobRunner(
            settings, app.state.session_factory, app.state.storage, app.state.video_format
        )
        app.state.runner.recover_stuck_jobs()
        yield
        app.state.runner.shutdown()
        engine.dispose()

    app = FastAPI(title="Image-to-Video", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Range", "Accept-Ranges", "Content-Length"],
    )
    app.include_router(health.router, prefix="/api/v1")
    app.include_router(videos.router, prefix="/api/v1")
    return app


app = create_app()
