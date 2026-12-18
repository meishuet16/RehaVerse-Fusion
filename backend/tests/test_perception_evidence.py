"""Original received quality and explicit expected-slot handoff regressions."""

from dataclasses import replace

import pytest

from app.contracts.models import ExerciseId, PauseResult, PauseStatus
from app.perception import FeatureConfig, QualityConfig, prepare_pair, slot_evidence, validate_with_evidence
from tests.test_perception import _pose_sequence, _repetition


def test_received_mask_reasons_and_absent_slots_are_distinct():
    sequence = _pose_sequence([0.0] * 40, invalid_indices={3})
    evidence = validate_with_evidence(sequence, ExerciseId.FORWARD_ARM_RAISE)
    assert evidence.frames[3].valid is False
    assert "FRAME_NOT_DETECTED" in evidence.frames[3].reasons
    assert evidence.frames[2].valid is True
    assert evidence.frames[2].reasons == ()
    slots = [(f.frame_index, f.t_ms) for f in sequence.frames]
    received = replace(evidence, frames=tuple(f for f in evidence.frames if f.frame_id != 7))
    rows = slot_evidence(received, slots)
    assert rows[3]["state"] == "INVALID"
    assert rows[7]["state"] == "ABSENT"
    assert rows[7]["reason_codes"] == ["MISSING_OBSERVATION"]
    assert rows[8]["state"] == "VALID"
    with pytest.raises(ValueError):
        slot_evidence(evidence, slots[:-1])


@pytest.mark.parametrize(
    "times",
    [(-0.5,), (float("nan"),), (float("inf"),), (float("-inf"),), (0, 0), (1, 0)],
)
def test_slot_schedule_rejects_invalid_times(times):
    evidence = validate_with_evidence(_pose_sequence([0.0] * 40), ExerciseId.FORWARD_ARM_RAISE)
    empty = replace(evidence, frames=())
    with pytest.raises(ValueError, match="finite nonnegative increasing times"):
        slot_evidence(empty, list(enumerate(times)))


def test_slot_schedule_accepts_zero_and_preserves_received_time():
    evidence = validate_with_evidence(_pose_sequence([0.0] * 40), ExerciseId.FORWARD_ARM_RAISE)
    frame = replace(evidence.frames[0], t_ms=0.25)
    rows = slot_evidence(replace(evidence, frames=(frame,)), [(frame.frame_id, 0), (1, 33)])
    assert rows[0]["t_ms"] == 0
    assert rows[0]["received_t_ms"] == 0.25
    assert rows[1]["state"] == "ABSENT"


def test_partial_pause_keeps_spatial_evidence_and_withholds_priority():
    reference = _pose_sequence(_repetition(90))
    pair = prepare_pair(
        reference, reference, ExerciseId.FORWARD_ARM_RAISE, feature_config=FeatureConfig(up_vector=(0, -1, 0))
    )
    pause = PauseResult(
        status=PauseStatus.UNAVAILABLE,
        duration_ms=None,
        reason_codes=["UNRESOLVED_GAP"],
        algorithm_version="test-original-time",
    )
    features = pair.feature_result(pause)
    assert features.range_deficit_deg.value == 0
    assert features.trunk_lean_deg.value == 0
    assert features.pause_duration_ms.value is None
    for result in pair.priorities(pause):
        assert result.priority is None
        assert "UNRESOLVED_GAP" in result.reason_codes
    assert [frame.valid for frame in pair.attempt_frame_evidence] == pair.attempt_quality.valid_mask


def test_attempt_quality_uses_independent_capture_rate():
    reference = _pose_sequence([0.0] * 61)
    attempt = _pose_sequence([0.0] * 31)
    attempt = attempt.model_copy(
        update={
            "frames": [f.model_copy(update={"t_ms": i * 1000 / 15}) for i, f in enumerate(attempt.frames)],
        }
    )
    pair = prepare_pair(
        reference,
        attempt,
        ExerciseId.FORWARD_ARM_RAISE,
        attempt_quality_config=QualityConfig(nominal_fps=15, version="independent-attempt-15"),
    )
    assert pair.attempt_quality.total_count == 31
    assert pair.attempt_quality.usable_count == 31
    assert pair.attempt_quality.config_version == "independent-attempt-15"
