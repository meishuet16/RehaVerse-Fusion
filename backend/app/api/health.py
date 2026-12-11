"""Infrastructure health endpoints (developer-facing, never shown as UI cards).

* ``GET /api/v1/health``       — process is up and serving requests.
* ``GET /api/v1/health/ready`` — required infrastructure (SQLite + migrations) is usable.

Optional hardware, model weights, datasets and GPUs are deliberately not checked:
the core application must be ready without them.
"""

from __future__ import annotations

import logging
import sqlite3
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app import __version__
from app.api.deps import DatabaseDep
from app.core.errors import AppError
from app.core.responses import Envelope, envelope
from app.db import migrate

router = APIRouter(prefix="/health", tags=["health"])
logger = logging.getLogger("rehaverse.health")


class HealthStatus(BaseModel):
    status: Literal["ok"]
    service: str
    version: str


class ReadinessStatus(BaseModel):
    status: Literal["ready"]
    checks: dict[str, Literal["ok"]]


@router.get("", response_model=Envelope[HealthStatus])
def health() -> Envelope[HealthStatus]:
    return envelope(HealthStatus(status="ok", service="rehaverse-fusion-backend", version=__version__))


@router.get(
    "/ready",
    response_model=Envelope[ReadinessStatus],
    responses={503: {"description": "A required dependency is not ready"}},
)
def ready(db: DatabaseDep) -> Envelope[ReadinessStatus]:
    checks: dict[str, str] = {}

    try:
        with db.connection() as conn:
            conn.execute("SELECT 1").fetchone()
            fk = conn.execute("PRAGMA foreign_keys").fetchone()[0]
        checks["database"] = "ok"
        checks["foreign_keys"] = "ok" if fk == 1 else "disabled"
    except sqlite3.Error as exc:
        logger.warning("readiness_database_failed", extra={"error_type": type(exc).__name__})
        checks["database"] = "unavailable"

    if checks.get("database") == "ok":
        try:
            checks["migrations"] = "ok" if not migrate.pending(db) else "pending"
        except (sqlite3.Error, ValueError) as exc:
            logger.warning("readiness_migrations_failed", extra={"error_type": type(exc).__name__})
            checks["migrations"] = "unavailable"

    if any(value != "ok" for value in checks.values()):
        raise AppError("SERVICE_NOT_READY", "The service is not ready.", status_code=503, details=checks)

    return envelope(ReadinessStatus(status="ready", checks=checks))  # type: ignore[arg-type]
