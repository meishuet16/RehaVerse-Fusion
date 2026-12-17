"""Bounds for submitted landmark sequences and the thin mapping to P3's input model. Owner: P1."""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from app.contracts.models import CameraMetadata, PoseSequence
from app.core.errors import AppError
from app.core.shared_contract import shared

MAX_FRAMES = 1_200
MAX_DURATION_MS = 20_000.0
MAX_LANDMARKS_PER_FRAME = 33


def check_bounds(sequence: Any) -> None:
    """Reject oversized or too long sequences before any numerical work."""
    frames = sequence.frames
    reasons = []
    if len(frames) > MAX_FRAMES:
        reasons.append("TOO_MANY_FRAMES")
    elif frames and frames[-1].t_ms - frames[0].t_ms > MAX_DURATION_MS:
        reasons.append("CAPTURE_TOO_LONG")
    if any(len(frame.landmarks) > MAX_LANDMARKS_PER_FRAME for frame in frames[: MAX_FRAMES + 1]):
        reasons.append("TOO_MANY_LANDMARKS")
    if reasons:
        raise AppError(
            "INVALID_DATA",
            "The landmark sequence exceeds the accepted limits.",
            status_code=422,
            details={"reason_codes": reasons},
        )


def to_pose_sequence(sequence: Any, capture_fps: float | None) -> PoseSequence:
    """Map a shared v1 ``Sequence`` to the runtime ``PoseSequence`` that P3 and P4 consume.

    ``capture_fps`` comes from the stored reference capture profile. Shared v1 has no
    frame-rate field; without a recorded value P3 reports the cadence as unverified.
    """
    try:
        return PoseSequence(
            source=sequence.source,
            coordinate_space=sequence.coordinate_space,
            camera_metadata=CameraMetadata(
                requested_fps=capture_fps,
                pipeline_version=sequence.pipeline_version,
                framing_protocol_revision=sequence.framing_revision,
            ),
            frames=[frame.model_dump() for frame in sequence.frames],
        )
    except ValidationError as exc:
        raise AppError("INVALID_DATA", "The landmark sequence is invalid.", status_code=422) from exc


def dump(sequence: Any) -> str:
    return sequence.model_dump_json()


def load(data: str) -> Any:
    return shared.Sequence.model_validate_json(data)
