from dataclasses import replace

import pytest

from app.perception import prepare_pair
from app.replay import perception_adapter as adapter
from tests.replay.test_perception_integration import BINDING, CONFIG, EXERCISE, sequences
from tests.test_perception import _pose_sequence, _repetition


def test_raw_prepared_pair_cannot_be_mixed_with_different_landmarks():
    ref, _ = sequences()
    altered = _pose_sequence([angle * 2 / 3 for angle in _repetition(90)])
    original = prepare_pair(ref, ref, EXERCISE, feature_config=CONFIG)
    correct = adapter.analyse_perception_pair(ref, altered, EXERCISE, CONFIG, BINDING)
    assert correct.prepared.features.range_deficit_deg == pytest.approx(27)
    assert correct.replay.alignment.raw_cost_deg == pytest.approx(340)
    with pytest.raises(ValueError, match="UNBOUND_PREPARED_PAIR"):
        adapter.adapt_prepared(original, ref, altered, EXERCISE, CONFIG, BINDING)


@pytest.mark.parametrize("change", ["coordinates", "swapped", "revision", "config", "mask", "matching"])
def test_private_binding_covers_actual_sources_configs_and_prepared_provenance(change):
    ref, attempt = sequences()
    bound = adapter.prepare_bound_pair(ref, attempt, EXERCISE, CONFIG, BINDING)
    config, binding = CONFIG, BINDING
    if change == "coordinates":
        attempt.frames[0].landmarks[0] = attempt.frames[0].landmarks[0].model_copy(update={"x": 9})
    if change == "swapped":
        ref, attempt = attempt, ref
    if change == "revision":
        binding = replace(binding, revision=2)
    if change == "config":
        config = replace(config, up_vector=(1, 0, 0))  # unchanged version string
    if change == "mask":
        bound.pair.attempt_quality.valid_mask[0] = False
    if change == "matching":
        assert (
            adapter.adapt_prepared(bound, ref, attempt, EXERCISE, config, binding).pause.duration_ms == 1500
        )
    else:
        with pytest.raises(ValueError, match="SOURCE_BINDING_MISMATCH"):
            adapter.adapt_prepared(bound, ref, attempt, EXERCISE, config, binding)


@pytest.mark.parametrize("side", ["REFERENCE", "ATTEMPT"])
def test_quality_failure_keeps_the_actual_source_reasons(side):
    ref, attempt = sequences()
    short = _pose_sequence([0.0] * 5)
    if side == "REFERENCE":
        ref = short
    else:
        attempt = short
    result = adapter.analyse_perception_pair(ref, attempt, EXERCISE, CONFIG, BINDING)
    assert side + "_UNASSESSABLE" in result.replay.reason_codes
    assert side + "_UNASSESSABLE" in result.pause.reason_codes
    assert "MISSING_REFERENCE" not in result.replay.reason_codes
    assert result.pause.duration_ms is None and result.fuzzy.priority is None


@pytest.mark.parametrize("exercise", list(adapter.ExerciseId))
def test_both_exercise_categories_use_same_bound_orchestration_without_second_geometry_pass(
    exercise, monkeypatch
):
    ref, attempt = sequences()
    original = adapter.prepare_pair
    calls = []

    def count(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(adapter, "prepare_pair", count)
    result = adapter.analyse_perception_pair(
        ref, attempt, exercise, CONFIG, replace(BINDING, exercise=exercise)
    )
    assert result.pause.duration_ms == 1500 and len(calls) == 1
