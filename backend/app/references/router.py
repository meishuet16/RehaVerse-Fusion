"""Exercise catalogue and (future) reference APIs. Owner: P1.

``GET /exercises`` returns the two supported exercise categories. It identifies
categories only — no target range, repetitions or intensity is prescribed.
Reference listing/creation/approval (``/references``) is not implemented in
Phase 0 and is therefore not registered.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.contracts.models import ExerciseId, ExerciseSummary
from app.core.responses import Envelope, envelope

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
