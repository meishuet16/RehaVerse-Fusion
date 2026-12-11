from dataclasses import FrozenInstanceError, replace

import pytest

from app.replay.angle_inputs import (
    AngleSample,
    InputConfig,
    ReplayInputError,
    input_readiness,
    mask_received_samples,
    validate_samples,
)
from app.replay.angle_track import AngleTrack, require_compatible

from .annotations import (
    ASCENDING_HOLD_DURATION_MS,
    ASCENDING_HOLD_END_MS,
    ASCENDING_HOLD_START_MS,
    PAUSED_DURATION_MS,
    REFERENCE_DURATION_MS,
)
from .helpers import load_synthetic_angles


def test_fixture_loading_annotations_and_precision_without_algorithms():
    reference = load_synthetic_angles("angle_reference_61.json")
    paused = load_synthetic_angles("angle_paused_106.json", bilateral=True)
    assert len(reference.samples) == 61 and len(paused.samples) == 106
    assert reference.samples[-1].t_ms == REFERENCE_DURATION_MS
    assert paused.samples[-1].t_ms == PAUSED_DURATION_MS
    assert reference.samples[1].t_ms == 33.333  # retain stored precision; no FPS reconstruction
    assert paused.samples[15].t_ms == ASCENDING_HOLD_START_MS
    assert paused.samples[60].t_ms == ASCENDING_HOLD_END_MS
    assert ASCENDING_HOLD_END_MS - ASCENDING_HOLD_START_MS == ASCENDING_HOLD_DURATION_MS
    assert all(s.angles_deg == (45.0, 45.0) for s in paused.samples[15:61])
    assert paused.active_sides == ("LEFT", "RIGHT") and "test replication" in paused.provenance
    with pytest.raises(FrozenInstanceError):
        reference.samples[0].t_ms = 20


def test_mask_is_positional_preserves_sparse_ids_clocks_and_missing_observations():
    original = (
        AngleSample(10, 0, (10,)),
        AngleSample(99, 71.125, (20,)),
        AngleSample(200, 300.75, None, False),
    )
    masked = mask_received_samples(original, (True, False, True), expected_channels=1)
    assert [s.frame_id for s in masked] == [10, 99, 200]
    assert [s.t_ms for s in masked] == [0, 71.125, 300.75]
    assert masked[1].angles_deg is None and original[1].angles_deg == (20,)
    assert masked[2].angles_deg is None and masked[2].continuous_from_previous is False


@pytest.mark.parametrize(
    "mask,code",
    [
        ((True,), "MASK_LENGTH_MISMATCH"),
        ((True, False, True), "MASK_LENGTH_MISMATCH"),
        ((True, 1), "INVALID_MASK"),
    ],
)
def test_invalid_mask_reason_codes(mask, code):
    with pytest.raises(ReplayInputError) as error:
        mask_received_samples(
            (AngleSample(10, 0, (0,)), AngleSample(99, 100, (1,))), mask, expected_channels=1
        )
    assert error.value.code == code


@pytest.mark.parametrize(
    "samples,code",
    [
        ((), "EMPTY_SEQUENCE"),
        ((AngleSample(0, -1, (0,)),), "INVALID_TIMESTAMP"),
        ((AngleSample(0, 0, (0,)), AngleSample(0, 1, (1,))), "NONINCREASING_FRAME_ID"),
        ((AngleSample(0, 0, (0,)), AngleSample(1, 0, (1,))), "NONINCREASING_TIMESTAMP"),
        ((AngleSample(0, 0, (float("inf"),)),), "INVALID_ANGLE"),
        ((AngleSample(0, 0, (float("nan"),)),), "INVALID_ANGLE"),
        ((AngleSample(0, 10**1000, (0,)),), "INVALID_TIMESTAMP"),
        ((AngleSample(0, 0, (0,)), AngleSample(1, 100, (1, 2))), "CHANNEL_MISMATCH"),
        ((AngleSample(0, 0, (0,), 1),), "INVALID_CONTINUITY"),
        ((None,), "INVALID_SAMPLE"),
    ],
)
def test_malformed_inputs_have_deterministic_codes_without_sorting(samples, code):
    with pytest.raises(ReplayInputError) as error:
        validate_samples(samples)
    assert error.value.code == code
    assert error.value.input_version == "p4-internal-angle-input-v1"


def test_empty_short_and_all_missing_have_versioned_structural_unavailability():
    for samples, code in [
        ((), "EMPTY_SEQUENCE"),
        ((AngleSample(10, 0, (0,)),), "INSUFFICIENT_OBSERVATIONS"),
        ((AngleSample(10, 0, None), AngleSample(20, 100, None)), "NO_OBSERVATIONS"),
    ]:
        result = input_readiness(samples, 1)
        assert result.status == "UNAVAILABLE" and result.reason_codes == (code,)
        assert result.input_version == "p4-internal-angle-input-v1"
    seq = (AngleSample(0, 0, (0,)), AngleSample(1, 17.125, (1,)))
    assert input_readiness(seq, 1).status == "AVAILABLE"
    assert input_readiness(seq, 1, InputConfig(3)).status == "UNAVAILABLE"
    with pytest.raises(ReplayInputError, match="INVALID_INPUT_CONFIG"):
        input_readiness(seq, 1, InputConfig(0))


def test_metadata_order_and_unobserved_track_remain_explicit():
    fixture = load_synthetic_angles("angle_reference_61.json", bilateral=True)
    track = AngleTrack(fixture.samples, fixture.active_sides, "FORWARD_ARM_RAISE", "synthetic-v1", "profile1")
    assert track.position_to_frame_id == tuple(range(61))
    with pytest.raises(ReplayInputError, match="INCOMPATIBLE_METADATA"):
        require_compatible(track, replace(track, feature_version="v2"))
    with pytest.raises(ReplayInputError, match="INCOMPATIBLE_METADATA"):
        require_compatible(track, replace(track, coordinate_profile="profile2"))
    with pytest.raises(ReplayInputError, match="UNSUPPORTED_EXERCISE"):
        replace(track, exercise="unknown")
    missing = replace(track, samples=(AngleSample(10, 0, None), AngleSample(20, 100, None)))
    assert input_readiness(missing.samples, 2).status == "UNAVAILABLE"
