"""P3 unit tests for quality gating, geometry, and explainable reasoning."""

from __future__ import annotations

import math
from itertools import product

import pytest

from app.contracts.models import ExerciseId, Landmark, PoseFrame, PoseSequence, QualityStatus, SequenceSource
from app.perception import (
    FeatureConfig,
    extract_spatial_features,
    infer_crisp,
    infer_m07_crisp,
    infer_m07_fuzzy,
    infer_priority,
    prepare_pair,
    validate_sequence,
)


def _pose_sequence(angles: list[float], *, invalid_indices: set[int] | None = None) -> PoseSequence:
    invalid = invalid_indices or set()
    frames = []
    for index, angle in enumerate(angles):
        if index in invalid:
            frames.append(PoseFrame(frame_index=index, t_ms=index * 1000 / 30, landmarks=[], detected=False))
            continue
        radians = math.radians(angle)
        landmarks = [
            Landmark(id=11, x=-0.2, y=0, z=0, visibility=1),
            Landmark(id=12, x=0.2, y=0, z=0, visibility=1),
            Landmark(id=13, x=-0.2 - math.sin(radians), y=math.cos(radians), z=0, visibility=1),
            Landmark(id=14, x=0.2 + math.sin(radians), y=math.cos(radians), z=0, visibility=1),
            Landmark(id=15, x=-0.2 - 2 * math.sin(radians), y=2 * math.cos(radians), z=0, visibility=1),
            Landmark(id=16, x=0.2 + 2 * math.sin(radians), y=2 * math.cos(radians), z=0, visibility=1),
            Landmark(id=23, x=-0.2, y=1, z=0, visibility=1),
            Landmark(id=24, x=0.2, y=1, z=0, visibility=1),
        ]
        frames.append(
            PoseFrame(frame_index=index, t_ms=index * 1000 / 30, landmarks=landmarks, detected=True)
        )
    return PoseSequence(source=SequenceSource.SYNTHETIC, coordinate_space="WORLD_M", frames=frames)


def _repetition(max_angle: int) -> list[float]:
    ascent = list(range(0, max_angle + 1, 3))
    descent = list(range(max_angle - 3, -1, -3))
    return [float(value) for value in ascent + descent]


def test_quality_gate_counts_explicit_missing_slots_and_accepts_exact_boundary() -> None:
    # Distribute missing frames so the independent 250 ms gap limit is respected.
    sequence = _pose_sequence([0.0] * 100, invalid_indices=set(range(4, 100, 5)))
    result = validate_sequence(sequence, ExerciseId.FORWARD_ARM_RAISE)
    assert result.total_count == 100
    assert result.usable_count == 80
    assert result.usable_ratio == 0.8
    assert result.valid_mask == [True, True, True, True, False] * 20
    assert result.status is QualityStatus.ASSESSABLE

    rejected = _pose_sequence([0.0] * 61, invalid_indices=set(range(45, 61)))
    rejected_result = validate_sequence(rejected, ExerciseId.FORWARD_ARM_RAISE)
    assert rejected_result.usable_count == 45
    assert rejected_result.total_count == 61
    assert rejected_result.status is QualityStatus.UNASSESSABLE


def test_quality_gate_rejects_empty_short_and_long_gap_sequences() -> None:
    empty = _pose_sequence([])
    assert "EMPTY_SEQUENCE" in validate_sequence(empty, ExerciseId.FORWARD_ARM_RAISE).reason_codes
    short = _pose_sequence([0.0] * 10)
    assert validate_sequence(short, ExerciseId.FORWARD_ARM_RAISE).status is QualityStatus.UNASSESSABLE

    long_gap = _pose_sequence([0.0] * 100, invalid_indices=set(range(30, 51)))
    assert "LONG_UNOBSERVED_GAP" in validate_sequence(long_gap, ExerciseId.FORWARD_ARM_RAISE).reason_codes


def test_features_use_original_frames_and_report_per_side_excursion() -> None:
    reference = _pose_sequence(_repetition(90))
    attempt = _pose_sequence(_repetition(45))
    ref_quality = validate_sequence(reference, ExerciseId.FORWARD_ARM_RAISE)
    attempt_quality = validate_sequence(attempt, ExerciseId.FORWARD_ARM_RAISE)
    result = extract_spatial_features(
        reference,
        attempt,
        masks=(ref_quality.valid_mask, attempt_quality.valid_mask),
        feature_config=FeatureConfig(up_vector=(0, -1, 0)),
    )
    assert result.reference_range_deg == pytest.approx(81.0)
    assert result.observed_range_deg == pytest.approx(40.5)
    assert result.range_deficit_deg == pytest.approx(40.5)
    assert result.trunk_lean_deg == 0.0
    assert result.trunk_lean_difference_deg == 0.0
    assert result.per_side["LEFT"].deficit_deg == pytest.approx(40.5)
    assert result.per_side["RIGHT"].deficit_deg == pytest.approx(40.5)


def test_geometry_marks_unconfigured_vertical_unavailable() -> None:
    sequence = _pose_sequence(_repetition(90))
    quality = validate_sequence(sequence, ExerciseId.SHOULDER_ABDUCTION)
    result = extract_spatial_features(sequence, sequence, (quality.valid_mask, quality.valid_mask))
    assert result.range_deficit_deg == 0.0
    assert result.trunk_lean_deg is None
    assert "VERTICAL_CALIBRATION_UNAVAILABLE" in result.reason_codes


def test_handoff_keeps_unavailable_pause_null_and_withholds_rejected_results() -> None:
    reference = _pose_sequence(_repetition(90))
    attempt = _pose_sequence(_repetition(60))
    pair = prepare_pair(
        reference,
        attempt,
        ExerciseId.FORWARD_ARM_RAISE,
        feature_config=FeatureConfig(up_vector=(0, -1, 0)),
    )
    features = pair.feature_result(None)
    assert features is not None
    assert features.range_deficit_deg.value is not None
    assert features.pause_duration_ms.value is None
    assert pair.priorities(None)[0].priority is None
    rejected = prepare_pair(reference, _pose_sequence([]), ExerciseId.FORWARD_ARM_RAISE)
    assert rejected.feature_result(None) is None


def test_fuzzy_and_crisp_outputs_are_explainable_and_missing_data_stays_null() -> None:
    low = infer_priority({"range_deficit_deg": 0, "trunk_lean_deg": 0}, pause_duration_ms=0)
    assert low.priority.value == "LOW"
    assert [rule.rule_id for rule in low.fired_rules] == ["R001"]

    medium = infer_priority({"range_deficit_deg": 30, "trunk_lean_deg": 0}, pause_duration_ms=0)
    assert medium.priority.value == "MEDIUM"
    assert [rule.rule_id for rule in medium.fired_rules] == ["R019"]
    assert medium.fired_rules[0].antecedents

    high = infer_priority({"range_deficit_deg": 30, "trunk_lean_deg": 15}, pause_duration_ms=0)
    assert high.priority.value == "HIGH"
    assert [rule.rule_id for rule in high.fired_rules] == ["R025"]

    missing = infer_priority({"range_deficit_deg": 0, "trunk_lean_deg": None}, pause_duration_ms=0)
    crisp = infer_crisp({"range_deficit_deg": 15, "trunk_lean_deg": 0}, pause_duration_ms=0)
    assert missing.priority is None
    assert crisp.priority.value == "MEDIUM"


def test_m07_rule_study_uses_two_inputs_without_pause_imputation() -> None:
    result = infer_m07_fuzzy(30, 0)
    assert result.priority.value == "MEDIUM"
    assert [rule.rule_id for rule in result.fired_rules] == ["M007"]
    assert infer_m07_fuzzy(30, None).priority is None
    assert infer_m07_crisp(15, 0).priority.value == "MEDIUM"


def test_all_27_fuzzy_combinations_and_overlapping_memberships_are_reported() -> None:
    range_values = (0.0, 15.0, 30.0)
    lean_values = (0.0, 8.0, 15.0)
    pause_values = (0.0, 800.0, 1_500.0)
    for index, (range_value, lean_value, pause_value) in enumerate(
        product(range_values, lean_values, pause_values), start=1
    ):
        result = infer_priority(
            {"range_deficit_deg": range_value, "trunk_lean_deg": lean_value},
            pause_duration_ms=pause_value,
        )
        assert result.priority is not None
        assert [rule.rule_id for rule in result.fired_rules] == [f"R{index:03d}"]

    overlap = infer_priority(
        {"range_deficit_deg": 10.0, "trunk_lean_deg": 6.5},
        pause_duration_ms=500.0,
    )
    assert len(overlap.fired_rules) > 1
    assert all(0 < rule.strength <= 1 for rule in overlap.fired_rules)
    assert (
        infer_priority({"range_deficit_deg": math.nan, "trunk_lean_deg": 0}, pause_duration_ms=0).priority
        is None
    )


def test_duplicate_landmarks_and_unsupported_exercise_are_rejected() -> None:
    sequence = _pose_sequence([0.0] * 40)
    first = sequence.frames[0]
    duplicated = first.model_copy(update={"landmarks": [*first.landmarks, first.landmarks[0]]})
    sequence = sequence.model_copy(update={"frames": [duplicated, *sequence.frames[1:]]})
    result = validate_sequence(sequence, "UNSUPPORTED")
    assert result.status is QualityStatus.UNASSESSABLE
    assert "DUPLICATE_LANDMARKS" in result.reason_codes
    assert "UNSUPPORTED_EXERCISE" in result.reason_codes
