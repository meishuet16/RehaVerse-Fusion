"""Actual P3 extraction + P4 algorithms; synthetic geometry, not camera evidence."""

from dataclasses import replace

import pytest

from app.contracts.models import ExerciseId
from app.perception import FeatureConfig
from app.replay.perception_adapter import (
    ReferenceBinding,
    adapt_prepared,
    analyse_perception_pair,
    prepare_bound_pair,
)
from tests.test_perception import _pose_sequence, _repetition

CONFIG = FeatureConfig(up_vector=(0, -1, 0))
BINDING = ReferenceBinding("synthetic-reference", 1, True)  # test fact, not a real approval
EXERCISE = ExerciseId.FORWARD_ARM_RAISE


def sequences():
    normal = _repetition(90)
    paused = normal[:16] + [45.0] * 45 + normal[16:]
    return _pose_sequence(normal), _pose_sequence(paused)


def test_actual_landmark_to_pause_dtw_fuzzy_and_percentile_sensitivity():
    ref, attempt = sequences()
    normal = analyse_perception_pair(ref, ref, EXERCISE, CONFIG, BINDING)
    result = analyse_perception_pair(ref, attempt, EXERCISE, CONFIG, BINDING)
    assert normal.pause.duration_ms == 0 and normal.fuzzy.priority == "LOW"
    assert len(ref.frames) == 61 and len(attempt.frames) == 106
    assert result.pause.duration_ms == pytest.approx(1500)
    assert result.pause.start_ms == pytest.approx(500)
    assert result.pause.end_ms == pytest.approx(2000)
    assert result.replay.alignment.raw_cost_deg == pytest.approx(0, abs=1e-10)
    assert result.fuzzy.priority == "MEDIUM" and result.fuzzy.fired_rules
    assert result.prepared.features.reference_range_deg == pytest.approx(81)
    assert result.prepared.features.observed_range_deg == pytest.approx(74.25)
    assert result.prepared.features.range_deficit_deg == pytest.approx(6.75)


@pytest.mark.parametrize(
    "mode", ["rejected", "missing", "duplicate_time", "version", "no_features", "unapproved", "sparse"]
)
def test_failures_and_original_identity(mode):
    ref, attempt = sequences()
    binding = BINDING
    if mode == "rejected":
        attempt = _pose_sequence([0.0] * 5)
    if mode == "missing":
        attempt.frames[30] = attempt.frames[30].model_copy(update={"landmarks": [], "detected": False})
    if mode == "duplicate_time":
        attempt.frames[30] = attempt.frames[30].model_copy(update={"t_ms": attempt.frames[29].t_ms})
    if mode == "unapproved":
        binding = replace(binding, approved=False)
    if mode == "sparse":
        attempt = attempt.model_copy(
            update={
                "frames": [
                    f.model_copy(update={"frame_index": 100 + f.frame_index * 7}) for f in attempt.frames
                ]
            }
        )
    pair = prepare_bound_pair(ref, attempt, EXERCISE, CONFIG, binding)
    if mode == "version":
        pair.pair.attempt_angles[0]["extractor_version"] = "wrong"
    if mode == "no_features":
        pair = replace(pair, pair=replace(pair.pair, features=None))
    if mode in ("duplicate_time", "version", "no_features"):
        with pytest.raises(ValueError):
            adapt_prepared(pair, ref, attempt, EXERCISE, CONFIG, binding)
        return
    result = adapt_prepared(pair, ref, attempt, EXERCISE, CONFIG, binding)
    if mode == "sparse":
        assert attempt.frames[-1].frame_index == 835
        assert result.prepared.reasons  # P3 schedule/slot policy rejects this sparse capture.
        assert result.pause.duration_ms is None
    else:
        assert result.pause.duration_ms is None
        assert result.fuzzy.priority is None


def test_reference_exercise_binding_is_required():
    ref, attempt = sequences()
    with pytest.raises(ValueError, match="INCOMPATIBLE_EXERCISE"):
        analyse_perception_pair(ref, attempt, ExerciseId.SHOULDER_ABDUCTION, CONFIG, BINDING)


def test_missing_vertical_calibration_withholds_actual_priority():
    ref, attempt = sequences()
    result = analyse_perception_pair(ref, attempt, EXERCISE, FeatureConfig(), BINDING)
    assert result.fuzzy.priority is None
    assert "VERTICAL_CALIBRATION_UNAVAILABLE" in result.fuzzy.reason_codes
