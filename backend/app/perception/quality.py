"""Pose sequence validation and P3 quality gate."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from pydantic import ValidationError

from app.contracts.models import ExerciseId, PoseSequence, QualityResult, QualityStatus
from app.perception.config import QualityConfig, default_quality_config
from app.perception.features import angle_series


def _as_sequence(sequence: PoseSequence | Mapping[str, Any]) -> PoseSequence:
    if isinstance(sequence, PoseSequence):
        return sequence
    return PoseSequence.model_validate(sequence)


def _validate_sequence(
    sequence: PoseSequence | Mapping[str, Any],
    exercise_id: ExerciseId | str,
    quality_config: QualityConfig | None = None,
    *,
    frame_reasons: list[set[str]] | None = None,
) -> QualityResult:
    """Validate one bounded sequence and retain a mask aligned to its input frames.

    The denominator includes explicit undetected frames and any inferred missing
    cadence slots. Inferred slots have no corresponding mask entry.
    """
    quality_config = quality_config or default_quality_config()
    raw_frames = sequence.frames if isinstance(sequence, PoseSequence) else sequence.get("frames", [])
    frame_count = len(raw_frames) if isinstance(raw_frames, (list, tuple)) else 0
    mask = [False] * frame_count
    frame_reasons = frame_reasons if frame_reasons is not None else []
    frame_reasons.extend(set() for _ in range(frame_count))
    reasons: set[str] = set()
    try:
        parsed = _as_sequence(sequence)
    except (ValidationError, TypeError, ValueError):
        for codes in frame_reasons:
            codes.add("INVALID_SEQUENCE")
        return QualityResult(
            status=QualityStatus.UNASSESSABLE,
            reason_codes=["INVALID_SEQUENCE"],
            usable_count=0,
            total_count=frame_count,
            usable_ratio=0.0 if frame_count else None,
            valid_mask=mask,
            config_version=quality_config.version,
        )

    if str(exercise_id) not in {item.value for item in ExerciseId}:
        reasons.add("UNSUPPORTED_EXERCISE")
    if parsed.coordinate_space != quality_config.coordinate_space:
        reasons.add("INCOMPATIBLE_COORDINATES")
    if not parsed.frames:
        reasons.add("EMPTY_SEQUENCE")

    required = set(quality_config.required_landmark_ids)
    nominal_interval_ms = 1_000.0 / quality_config.nominal_fps
    inferred_slots = 0
    previous = None

    for index, frame in enumerate(parsed.frames):
        codes = frame_reasons[index]
        ids = [landmark.id for landmark in frame.landmarks]
        duplicate_ids = len(ids) != len(set(ids))
        if duplicate_ids:
            codes.add("DUPLICATE_LANDMARKS")

        landmarks = {landmark.id: landmark for landmark in frame.landmarks}
        frame_usable = frame.detected and not duplicate_ids
        if not frame.detected:
            codes.add("FRAME_NOT_DETECTED")
        if frame.capture_issue == "OUT_OF_FRAME":
            frame_usable = False
            codes.add("OUT_OF_FRAME")
        if frame.capture_issue == "SEVERE_OCCLUSION":
            frame_usable = False
            codes.add("SEVERE_OCCLUSION")
        for landmark_id in required:
            landmark = landmarks.get(landmark_id)
            if landmark is None:
                frame_usable = False
                codes.add("MISSING_REQUIRED_LANDMARK")
                continue
            coords = (landmark.x, landmark.y, landmark.z)
            if not all(math.isfinite(value) for value in coords):
                frame_usable = False
                codes.add("INVALID_LANDMARK")
            if landmark.visibility is None or landmark.visibility < quality_config.minimum_visibility:
                frame_usable = False
                codes.add("LOW_TRACKING_QUALITY")
            if landmark.presence is not None and landmark.presence < quality_config.minimum_presence:
                frame_usable = False
                codes.add("LOW_TRACKING_QUALITY")
        mask[index] = frame_usable

        if previous is not None:
            dt = frame.t_ms - previous.t_ms
            frame_delta = frame.frame_index - previous.frame_index
            if not math.isfinite(dt) or dt <= 0 or frame_delta <= 0:
                codes.add("INVALID_TIMESTAMP")
                mask[index] = False
                mask[index - 1] = False
                frame_reasons[index - 1].add("INVALID_TIMESTAMP")
            else:
                expected_slots = max(frame_delta, round(dt / nominal_interval_ms))
                inferred_slots += max(0, expected_slots - 1)
        previous = frame

    if parsed.coordinate_space == "WORLD_M":
        for i, row in enumerate(angle_series(parsed, mask)):
            if mask[i] and not row["valid"]:
                mask[i] = False
                frame_reasons[i].add("DEGENERATE_GEOMETRY")
    for codes in frame_reasons:
        reasons.update(codes)
    total_count = len(parsed.frames) + inferred_slots
    usable_count = sum(mask)
    ratio = usable_count / total_count if total_count else None
    valid_times = [frame.t_ms for frame, valid in zip(parsed.frames, mask, strict=True) if valid]
    valid_span_ms = max(valid_times) - min(valid_times) if len(valid_times) >= 2 else 0.0
    largest_gap_ms = max(
        (current - prior for prior, current in zip(valid_times, valid_times[1:], strict=False)),
        default=0.0,
    )
    if valid_times:
        largest_gap_ms = max(
            largest_gap_ms, valid_times[0] - parsed.frames[0].t_ms, parsed.frames[-1].t_ms - valid_times[-1]
        )
    elif parsed.frames:
        largest_gap_ms = parsed.frames[-1].t_ms - parsed.frames[0].t_ms

    if largest_gap_ms > quality_config.maximum_unobserved_gap_ms:
        reasons.add("LONG_UNOBSERVED_GAP")
    if usable_count < quality_config.minimum_usable_frames:
        reasons.add("INSUFFICIENT_DATA")
    if valid_span_ms < quality_config.minimum_valid_span_ms:
        reasons.add("INSUFFICIENT_DURATION")
    if ratio is None or ratio < quality_config.usable_ratio_threshold:
        reasons.add("LOW_USABLE_RATIO")

    fatal_reasons = {
        "UNSUPPORTED_EXERCISE",
        "INCOMPATIBLE_COORDINATES",
        "EMPTY_SEQUENCE",
        "DUPLICATE_LANDMARKS",
        "INVALID_TIMESTAMP",
        "INVALID_LANDMARK",
        "LONG_UNOBSERVED_GAP",
        "INSUFFICIENT_DATA",
        "INSUFFICIENT_DURATION",
        "LOW_USABLE_RATIO",
    }
    status = QualityStatus.UNASSESSABLE if reasons.intersection(fatal_reasons) else QualityStatus.ASSESSABLE
    return QualityResult(
        status=status,
        reason_codes=sorted(reasons),
        usable_count=usable_count,
        total_count=total_count,
        usable_ratio=ratio,
        valid_mask=mask,
        config_version=quality_config.version,
    )


def validate_compatible_pair(
    reference: PoseSequence | Mapping[str, Any],
    attempt: PoseSequence | Mapping[str, Any],
) -> list[str]:
    """Return compatibility reasons without changing either source sequence."""
    try:
        ref = _as_sequence(reference)
        current = _as_sequence(attempt)
    except (ValidationError, TypeError, ValueError):
        return ["INVALID_SEQUENCE"]
    reasons: list[str] = []
    if ref.coordinate_space != current.coordinate_space:
        reasons.append("INCOMPATIBLE_COORDINATES")
    if ref.schema_version != current.schema_version:
        reasons.append("INCOMPATIBLE_SCHEMA_VERSION")
    reference_metadata = ref.camera_metadata
    attempt_metadata = current.camera_metadata
    if reference_metadata and attempt_metadata:
        if (
            reference_metadata.pipeline_version
            and attempt_metadata.pipeline_version
            and reference_metadata.pipeline_version != attempt_metadata.pipeline_version
        ):
            reasons.append("INCOMPATIBLE_PIPELINE_VERSION")
        if (
            reference_metadata.framing_protocol_revision
            and attempt_metadata.framing_protocol_revision
            and reference_metadata.framing_protocol_revision != attempt_metadata.framing_protocol_revision
        ):
            reasons.append("INCOMPATIBLE_FRAMING_PROFILE")
    return reasons


def validate_sequence(
    sequence: PoseSequence | Mapping[str, Any],
    exercise_id: ExerciseId | str,
    quality_config: QualityConfig | None = None,
) -> QualityResult:
    """Validate pose quality with the existing public contract."""
    return _validate_sequence(sequence, exercise_id, quality_config)
