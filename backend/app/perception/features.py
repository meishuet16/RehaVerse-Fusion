"""Deterministic spatial features from original, quality-gated pose samples."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any

from pydantic import ValidationError

from app.contracts.models import PoseSequence
from app.perception.config import FeatureConfig, default_feature_config


@dataclass(frozen=True)
class SideExcursion:
    reference_deg: float | None
    observed_deg: float | None
    deficit_deg: float | None
    reference_samples: int
    observed_samples: int


@dataclass(frozen=True)
class SpatialFeatures:
    range_deficit_deg: float | None
    trunk_lean_deg: float | None
    reference_trunk_lean_deg: float | None
    trunk_lean_difference_deg: float | None
    reference_range_deg: float | None
    observed_range_deg: float | None
    per_side: dict[str, SideExcursion]
    attempt_start_ms: float | None
    attempt_end_ms: float | None
    extractor_version: str
    reason_codes: tuple[str, ...] = ()
    dominant_side: str | None = None
    uncertainty: str = (
        "Estimated from MediaPipe world landmarks; viewpoint, depth noise, and vertical calibration "
        "may affect values."
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _sequence(value: PoseSequence | Mapping[str, Any]) -> PoseSequence:
    return value if isinstance(value, PoseSequence) else PoseSequence.model_validate(value)


def _vector(a: Sequence[float], b: Sequence[float]) -> tuple[float, float, float]:
    return (b[0] - a[0], b[1] - a[1], b[2] - a[2])


def _angle_degrees(first: Sequence[float], second: Sequence[float]) -> float | None:
    first_norm = math.hypot(*first)
    second_norm = math.hypot(*second)
    if not all(math.isfinite(n) and n > 1e-12 for n in (first_norm, second_norm)):
        return None
    cosine = sum((a / first_norm) * (b / second_norm) for a, b in zip(first, second, strict=True))
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def _quantile(values: Sequence[float], probability: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def _coordinates(sequence: PoseSequence, frame_index: int) -> dict[int, tuple[float, float, float]]:
    return {
        landmark.id: (landmark.x, landmark.y, landmark.z)
        for landmark in sequence.frames[frame_index].landmarks
    }


def _angles_by_side(
    sequence: PoseSequence,
    mask: Sequence[bool],
    config: FeatureConfig,
) -> tuple[dict[str, list[tuple[int, float]]], list[float], list[int]]:
    arm_angles: dict[str, list[tuple[int, float]]] = {side: [] for side in config.active_sides}
    joint_map = {
        side: {"shoulder": shoulder, "elbow": elbow, "hip": hip}
        for side, shoulder, elbow, hip in config.joint_map
    }
    lean_angles: list[float] = []
    usable_indices: list[int] = []
    up = config.up_vector
    if up is not None:
        up_norm = math.sqrt(sum(value * value for value in up))
        up = tuple(value / up_norm for value in up)

    for index, valid in enumerate(mask):
        if not valid:
            continue
        points = _coordinates(sequence, index)
        if any(joint_id not in points for joint_id in (11, 12, 23, 24)):
            continue
        shoulder_center = tuple((points[11][axis] + points[12][axis]) / 2 for axis in range(3))
        hip_center = tuple((points[23][axis] + points[24][axis]) / 2 for axis in range(3))
        torso_down = _vector(shoulder_center, hip_center)
        for side in config.active_sides:
            joint_ids = joint_map[side]
            if joint_ids["elbow"] not in points or joint_ids["shoulder"] not in points:
                continue
            upper_arm = _vector(points[joint_ids["shoulder"]], points[joint_ids["elbow"]])
            angle = _angle_degrees(upper_arm, torso_down)
            if angle is not None:
                arm_angles[side].append((index, angle))
        if up is not None:
            torso_up = tuple(-value for value in torso_down)
            lean = _angle_degrees(torso_up, up)
            if lean is not None:
                lean_angles.append(lean)
        usable_indices.append(index)
    return arm_angles, lean_angles, usable_indices


def angle_series(
    sequence: PoseSequence, mask: Sequence[bool], config: FeatureConfig | None = None
) -> list[dict]:
    """Keep original frame IDs and timestamps, with null angles for unusable samples."""
    config = config or default_feature_config()
    if len(mask) != len(sequence.frames) or sequence.coordinate_space != "WORLD_M":
        raise ValueError("Expected one mask entry per world-coordinate frame")
    angles, _, _ = _angles_by_side(sequence, mask, config)
    lookup = {side: dict(samples) for side, samples in angles.items()}
    rows = []
    for i, frame in enumerate(sequence.frames):
        valid = all(i in samples for samples in lookup.values())
        rows.append(
            {
                "frame_index": frame.frame_index,
                "t_ms": frame.t_ms,
                "valid": valid,
                "angles_deg": {side: samples[i] for side, samples in lookup.items()} if valid else None,
                "extractor_version": config.version,
            }
        )
    return rows


def extract_spatial_features(
    reference: PoseSequence | Mapping[str, Any],
    attempt: PoseSequence | Mapping[str, Any],
    masks: tuple[Sequence[bool], Sequence[bool]] | None = None,
    feature_config: FeatureConfig | None = None,
) -> SpatialFeatures:
    """Compute P95–P05 arm excursion and calibrated-vertical trunk lean.

    ``masks`` is ``(reference_mask, attempt_mask)`` from the corresponding P3
    quality validations. No interpolation, resampling, or DTW alignment is used.
    """
    feature_config = feature_config or default_feature_config()
    reasons: set[str] = set()
    try:
        ref = _sequence(reference)
        current = _sequence(attempt)
    except (ValidationError, TypeError, ValueError):
        return SpatialFeatures(
            None, None, None, None, None, None, {}, None, None, feature_config.version, ("INVALID_SEQUENCE",)
        )

    if ref.coordinate_space != current.coordinate_space:
        reasons.add("INCOMPATIBLE_COORDINATES")
    if ref.coordinate_space != "WORLD_M":
        reasons.add("INCOMPATIBLE_COORDINATES")
    if masks is None:
        return SpatialFeatures(
            None,
            None,
            None,
            None,
            None,
            None,
            {},
            None,
            None,
            feature_config.version,
            ("QUALITY_MASK_REQUIRED",),
        )
    ref_mask, attempt_mask = masks
    if len(ref_mask) != len(ref.frames) or len(attempt_mask) != len(current.frames):
        return SpatialFeatures(
            None, None, None, None, None, None, {}, None, None, feature_config.version, ("INVALID_MASK",)
        )
    if reasons:
        return SpatialFeatures(
            None, None, None, None, None, None, {}, None, None, feature_config.version, tuple(sorted(reasons))
        )

    ref_angles, ref_lean, _ = _angles_by_side(ref, ref_mask, feature_config)
    attempt_angles, attempt_lean, attempt_indices = _angles_by_side(current, attempt_mask, feature_config)

    side_results: dict[str, SideExcursion] = {}
    deficits: list[float] = []
    ref_ranges: list[float] = []
    attempt_ranges: list[float] = []
    for side in feature_config.active_sides:
        ref_values = [angle for _, angle in ref_angles[side]]
        attempt_values = [angle for _, angle in attempt_angles[side]]
        ref_low, ref_high = _quantile(ref_values, 0.05), _quantile(ref_values, 0.95)
        attempt_low, attempt_high = _quantile(attempt_values, 0.05), _quantile(attempt_values, 0.95)
        ref_range = ref_high - ref_low if ref_low is not None and ref_high is not None else None
        observed_range = (
            attempt_high - attempt_low if attempt_low is not None and attempt_high is not None else None
        )
        deficit = (
            max(0.0, ref_range - observed_range)
            if ref_range is not None and observed_range is not None
            else None
        )
        if ref_range is None or observed_range is None:
            reasons.add(f"FEATURE_UNAVAILABLE_{side}_RANGE")
        else:
            ref_ranges.append(ref_range)
            attempt_ranges.append(observed_range)
            deficits.append(deficit if deficit is not None else 0.0)
        side_results[side] = SideExcursion(
            reference_deg=ref_range,
            observed_deg=observed_range,
            deficit_deg=deficit,
            reference_samples=len(ref_values),
            observed_samples=len(attempt_values),
        )

    range_deficit = max(deficits) if len(deficits) == len(feature_config.active_sides) else None
    dominant = deficits.index(range_deficit) if range_deficit is not None else None
    reference_range = ref_ranges[dominant] if dominant is not None else None
    observed_range = attempt_ranges[dominant] if dominant is not None else None

    reference_lean = _quantile(ref_lean, 0.95) if feature_config.up_vector is not None else None
    attempt_trunk_lean = _quantile(attempt_lean, 0.95) if feature_config.up_vector is not None else None
    if feature_config.up_vector is None:
        reasons.add("VERTICAL_CALIBRATION_UNAVAILABLE")
    elif reference_lean is None or attempt_trunk_lean is None:
        reasons.add("FEATURE_UNAVAILABLE_TRUNK_LEAN")

    start_ms = min((current.frames[index].t_ms for index in attempt_indices), default=None)
    end_ms = max((current.frames[index].t_ms for index in attempt_indices), default=None)
    return SpatialFeatures(
        range_deficit_deg=range_deficit,
        trunk_lean_deg=attempt_trunk_lean,
        reference_trunk_lean_deg=reference_lean,
        trunk_lean_difference_deg=(attempt_trunk_lean - reference_lean)
        if attempt_trunk_lean is not None and reference_lean is not None
        else None,
        reference_range_deg=reference_range,
        observed_range_deg=observed_range,
        per_side=side_results,
        attempt_start_ms=start_ms,
        attempt_end_ms=end_ms,
        extractor_version=feature_config.version,
        reason_codes=tuple(sorted(reasons)),
        dominant_side=feature_config.active_sides[dominant] if dominant is not None else None,
    )
