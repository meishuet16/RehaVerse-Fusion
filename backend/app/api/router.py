"""Registers every feature router under ``/api/v1``. Owner: P1.

Feature owners implement their routers inside their own package and P1 adds a
single ``include_router`` line here. Unimplemented business endpoints are not
registered (the client receives a structured 404) rather than returning fake success.
"""

from fastapi import APIRouter, Depends

from app.api import health
from app.api.deps import require_evaluator
from app.auth import router as auth
from app.benchmark import router as benchmark
from app.references import router as references
from app.sessions import router as sessions

API_PREFIX = "/api/v1"

api_router = APIRouter(prefix=API_PREFIX)
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(references.router)
api_router.include_router(sessions.router)
api_router.include_router(benchmark.router, dependencies=[Depends(require_evaluator)])  # P2, evaluators only
# P4: review.router              (/sessions/{id}/reviews), replay.router (/sessions/{id}/replay)
# P3: perception services are invoked by the P1 orchestrator (app/sessions/orchestrator.py).
