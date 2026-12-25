"""FastAPI application factory.

Run locally::

    uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.router import API_PREFIX, api_router
from app.auth.throttle import LoginThrottle
from app.core.config import Settings, get_settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.core.middleware import BodyLimitMiddleware, RequestContextMiddleware
from app.db import migrate
from app.db.connection import Database
from app.replay.consent_gate import require_saved_replay_consent
from app.review.router import create_review_router
from app.review.sqlite_backend import get_review_backend
from app.sessions import retention
from app.sessions.router import replay_router

logger = logging.getLogger("rehaverse")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    database = Database(settings.database_path)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        if settings.auto_migrate:
            applied = migrate.apply_pending(database)
            if applied:
                logger.info("migrations_applied", extra={"count": len(applied)})
        logger.info("startup", extra={"environment": settings.environment, "version": __version__})
        sweep = asyncio.create_task(
            retention.sweep_forever(
                database,
                settings.unsaved_session_hours,
                settings.retention_sweep_minutes,
                settings.retention_days,
                settings.audit_retention_days,
            )
        )
        yield
        await retention.stop(sweep)
        logger.info("shutdown")

    is_dev = settings.environment != "production"
    app = FastAPI(
        title="RehaVerse Fusion API",
        version=__version__,
        lifespan=lifespan,
        docs_url=f"{API_PREFIX}/docs" if is_dev else None,
        redoc_url=None,
        openapi_url=f"{API_PREFIX}/openapi.json" if is_dev else None,
    )
    app.state.settings = settings
    app.state.database = database
    app.state.login_throttle = LoginThrottle(settings.login_max_failures, settings.login_lockout_seconds)

    register_error_handlers(app)
    # Added first so it is innermost: a 413 still gets CORS headers and a request id.
    app.add_middleware(BodyLimitMiddleware, max_bytes=settings.max_body_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "X-Request-ID", "Idempotency-Key"],
        expose_headers=["X-Request-ID"],
    )
    # Added last so it wraps everything, including CORS and error responses.
    app.add_middleware(RequestContextMiddleware)
    app.include_router(api_router)
    if settings.feature_saved_replay:
        app.include_router(
            replay_router, prefix=API_PREFIX, dependencies=[Depends(require_saved_replay_consent)]
        )
        app.include_router(create_review_router(get_review_backend), prefix=API_PREFIX)
    return app


app = create_app()
