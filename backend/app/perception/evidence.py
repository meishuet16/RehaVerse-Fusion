"""P3 quality handoff with explicit received frames and independently supplied slots."""

from dataclasses import dataclass

from app.contracts.models import ExerciseId, PoseSequence, QualityResult
from app.perception.config import QualityConfig
from app.perception.quality import _validate_sequence


@dataclass(frozen=True)
class FrameEvidence:
    frame_id: int
    t_ms: float
    valid: bool
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class QualityEvidence:
    quality: QualityResult
    frames: tuple[FrameEvidence, ...]
    version: str = "p3-frame-evidence-v1"


def validate_with_evidence(
    sequence: PoseSequence,
    exercise: ExerciseId,
    config: QualityConfig | None = None,
) -> QualityEvidence:
    """Keep each received position, including failed detection and rejected geometry."""
    reasons: list[set[str]] = []
    quality = _validate_sequence(sequence, exercise, config, frame_reasons=reasons)
    return QualityEvidence(
        quality,
        tuple(
            FrameEvidence(frame.frame_index, frame.t_ms, valid, tuple(sorted(codes)))
            for frame, valid, codes in zip(sequence.frames, quality.valid_mask, reasons, strict=True)
        ),
    )


def slot_evidence(
    evidence: QualityEvidence,
    expected_slots: list[tuple[int, float]],
) -> list[dict]:
    """Join an explicit P1 slot schedule. Sparse IDs alone never create absent slots."""
    import math

    if len({frame.frame_id for frame in evidence.frames}) != len(evidence.frames):
        raise ValueError("Duplicate received frame IDs")
    received = {frame.frame_id: frame for frame in evidence.frames}
    previous_id = -1
    previous_time = -1.0
    rows = []
    for slot_id, t_ms in expected_slots:
        if (
            type(slot_id) is not int
            or slot_id <= previous_id
            or not math.isfinite(t_ms)
            or t_ms < 0
            or t_ms <= previous_time
        ):
            raise ValueError(
                "Expected slots must have increasing IDs and finite nonnegative increasing times"
            )
        previous_id, previous_time = slot_id, t_ms
        frame = received.pop(slot_id, None)
        rows.append(
            {
                "frame_id": slot_id,
                "t_ms": t_ms,
                "received_t_ms": frame.t_ms if frame is not None else None,
                "state": "ABSENT" if frame is None else "VALID" if frame.valid else "INVALID",
                "reason_codes": ["MISSING_OBSERVATION"] if frame is None else list(frame.reasons),
            }
        )
    if received:
        raise ValueError("Received frames are absent from the expected schedule")
    return rows
