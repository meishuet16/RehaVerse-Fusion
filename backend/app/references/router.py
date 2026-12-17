"""Exercise catalogue and reference revision APIs. Owner: P1.

``GET /exercises`` returns the two supported exercise categories. It identifies
categories only — no target range, repetitions or intensity is prescribed.
``/references`` needs a signed-in trainee or supervisor. Creating, approving and
withdrawing revisions is supervisor-only.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.api.deps import CurrentActorDep, DatabaseDep
from app.auth.service import Actor
from app.contracts.models import ExerciseId, ExerciseSummary
from app.core.responses import Envelope, envelope
from app.core.shared_contract import shared
from app.references import service

router = APIRouter(tags=["exercises"])

EXERCISE_CATALOGUE: tuple[ExerciseSummary, ...] = (
    ExerciseSummary(
        exercise_id=ExerciseId.FORWARD_ARM_RAISE,
        label="Forward Arm Raise",
        summary="Raise one arm forward and upward in front of the body.",
    ),
    ExerciseSummary(
        exercise_id=ExerciseId.SHOULDER_ABDUCTION,
        label="Shoulder Abduction",
        summary="Raise one arm out to the side and upward.",
    ),
)


@router.get("/exercises", response_model=Envelope[list[ExerciseSummary]])
def list_exercises() -> Envelope[list[ExerciseSummary]]:
    return envelope(list(EXERCISE_CATALOGUE))


class ReferenceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    reference_id: str | None = Field(
        default=None, min_length=1, description="Set to add a new revision to a reference you created."
    )
    exercise_id: ExerciseId
    name: str = Field(min_length=1, max_length=120)
    provenance: str = Field(min_length=1, max_length=500)
    capture_fps: float | None = Field(default=None, gt=0, le=240)
    up_vector: tuple[float, float, float] | None = Field(
        default=None, description="Calibrated unit vertical. Without it trunk lean stays unavailable."
    )
    sequence: shared.Sequence

    @field_validator("up_vector")
    @classmethod
    def _unit(cls, value: tuple[float, float, float] | None) -> tuple[float, float, float] | None:
        if value is not None and abs(sum(x * x for x in value) - 1) > 1e-6:
            raise ValueError("up_vector must be unit length")
        return value


class ReferenceSummary(BaseModel):
    reference_id: str
    revision: int
    exercise_id: ExerciseId
    approval_status: str
    name: str
    provenance: str
    source: str
    quality_config_version: str
    approved_at: str | None


def _reader(actor: CurrentActorDep) -> Actor:
    if actor.role not in ("TRAINEE", "SUPERVISOR"):
        raise service.forbidden()
    return actor


def _supervisor(actor: CurrentActorDep) -> Actor:
    if actor.role != "SUPERVISOR":
        raise service.forbidden()
    return actor


ReaderDep = Annotated[Actor, Depends(_reader)]
SupervisorDep = Annotated[Actor, Depends(_supervisor)]
RevisionPath = Annotated[int, Path(ge=1, le=2**31)]


@router.get("/references", response_model=Envelope[list[ReferenceSummary]])
def list_references(exercise_id: ExerciseId, actor: ReaderDep, db: DatabaseDep) -> Any:
    return envelope(service.list_compatible(db, actor, exercise_id.value))


@router.post("/references", status_code=201, response_model=Envelope[ReferenceSummary])
def create_reference(body: ReferenceCreate, actor: SupervisorDep, db: DatabaseDep) -> Any:
    return envelope(service.create(db, actor, body))


@router.get("/references/{reference_id}/revisions/{revision}", response_model=Envelope[shared.ReferenceView])
def get_reference_revision(
    reference_id: str, revision: RevisionPath, actor: ReaderDep, db: DatabaseDep
) -> Any:
    return envelope(service.view(db, actor, reference_id, revision))


@router.post(
    "/references/{reference_id}/revisions/{revision}/approve", response_model=Envelope[ReferenceSummary]
)
def approve_reference(
    reference_id: str, revision: RevisionPath, actor: SupervisorDep, db: DatabaseDep
) -> Any:
    return envelope(service.approve(db, actor, reference_id, revision))


@router.post(
    "/references/{reference_id}/revisions/{revision}/withdraw", response_model=Envelope[ReferenceSummary]
)
def withdraw_reference(
    reference_id: str, revision: RevisionPath, actor: SupervisorDep, db: DatabaseDep
) -> Any:
    return envelope(service.withdraw(db, actor, reference_id, revision))
