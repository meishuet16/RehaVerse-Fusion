"""Read-only benchmark endpoints. Owner: P2. Registered by P1 in ``app/api/router.py``.

Paths are relative to the central ``/api/v1`` prefix:

* ``GET /benchmark/runs``: every verified, permitted aggregate run, as
  ``list[BenchmarkRun]``. ``[]`` when nothing is published (a legitimate empty state).
* ``GET /benchmark/runs/{run_id}``: one run. ``run_id`` may contain ``/``
  (``<run>/<model>``) and is matched only against already-validated records,
  never used to build a file path.

Errors use the shared envelope:

* ``404 NOT_FOUND`` for an unknown, unpublished, excluded or malformed id;
* ``503 BENCHMARK_EVIDENCE_UNAVAILABLE`` when the evidence index or permission
  registry cannot be read. That is not the same as "no results".

No mutation, training, file download or ML import. The module is optional
research tooling: it registers no startup hook and is not part of
``/health/ready``.

Access: no authentication exists in the app yet (``AUTH_DESIGN.md``). These
routes serve only aggregate evidence already published in the repository. When
P1 adds ``CurrentActorDep``, attach the agreed evaluator policy here.
"""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.benchmark.mapping import to_benchmark_run
from app.benchmark.repository import (
    SAFE_RUN_ID,
    BenchmarkRepository,
    EvidenceUnavailableError,
)
from app.contracts.models import BenchmarkRun
from app.core.errors import AppError
from app.core.responses import Envelope, envelope

logger = logging.getLogger("rehaverse.benchmark")

router = APIRouter(prefix="/benchmark", tags=["benchmark"])

_NOT_FOUND = AppError("NOT_FOUND", "The requested benchmark run was not found.", status_code=404)


def get_benchmark_repository() -> BenchmarkRepository:
    """Default evidence root ``docs/experiments``; tests override this dependency."""
    return BenchmarkRepository()


RepositoryDep = Annotated[BenchmarkRepository, Depends(get_benchmark_repository)]


def _unavailable(exc: EvidenceUnavailableError) -> AppError:
    logger.warning("benchmark_evidence_unavailable", extra={"reason": str(exc)})
    return AppError(
        "BENCHMARK_EVIDENCE_UNAVAILABLE",
        "Published benchmark evidence is currently unavailable.",
        status_code=503,
    )


_RESPONSES = {
    404: {"description": "Unknown or unpublished benchmark run"},
    503: {"description": "Benchmark evidence index or permission registry unavailable"},
}


@router.get("/runs", response_model=Envelope[list[BenchmarkRun]], responses={503: _RESPONSES[503]})
def list_benchmark_runs(repository: RepositoryDep, response: Response) -> Envelope[list[BenchmarkRun]]:
    response.headers["Cache-Control"] = "no-store"
    try:
        runs = repository.list_runs()
    except EvidenceUnavailableError as exc:
        raise _unavailable(exc) from exc
    return envelope([to_benchmark_run(run) for run in runs])


@router.get("/runs/{run_id:path}", response_model=Envelope[BenchmarkRun], responses=_RESPONSES)
def get_benchmark_run(run_id: str, repository: RepositoryDep, response: Response) -> Envelope[BenchmarkRun]:
    response.headers["Cache-Control"] = "no-store"
    if not SAFE_RUN_ID.fullmatch(run_id) or ".." in run_id:
        raise _NOT_FOUND
    try:
        run = repository.get_run(run_id)
    except EvidenceUnavailableError as exc:
        raise _unavailable(exc) from exc
    if run is None:
        raise _NOT_FOUND
    return envelope(to_benchmark_run(run))
