"""P4-internal synthetic PoC tests; no private requirements or shared wire changes."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from app.replay.angle_dtw import align_angles
from app.replay.angle_inputs import AngleSample
from app.replay.angle_pause import PauseConfig, measure_angle_holds

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures/synthetic"


def fixture(name):
    data = json.loads((FIXTURES / name).read_text())
    return tuple(
        AngleSample(i, t, (a,)) for i, (t, a) in enumerate(zip(data["t_ms"], data["angles_deg"], strict=True))
    )


def test_proposal_fixture_alignment_preserves_original_pause_and_inputs():
    reference = fixture("angle_reference_61.json")
    attempt = fixture("angle_paused_106.json")
    before = tuple(attempt)
    alignment = align_angles(reference, attempt)
    assert alignment.raw_cost_deg == alignment.mean_path_cost_deg == 0
    assert alignment.frame_pairs[0] == (0, 0)
    assert alignment.frame_pairs[-1] == (60, 105)
    for a, b in zip(alignment.frame_pairs, alignment.frame_pairs[1:], strict=False):
        assert (b[0] - a[0], b[1] - a[1]) in {(1, 0), (0, 1), (1, 1)}
    assert measure_angle_holds(reference, (81,)).longest_ms == 0
    pause = measure_angle_holds(attempt, (81,))
    assert pause.longest_ms == 1500
    assert (pause.intervals[0].start_ms, pause.intervals[0].end_ms) == (500, 2000)
    assert attempt == before


def test_dtw_known_nonzero_multichannel_cost_and_original_sparse_ids():
    ref = (AngleSample(10, 0, (0, 10)), AngleSample(20, 100, (10, 20)))
    att = (AngleSample(40, 0, (2, 12)), AngleSample(80, 100, (12, 22)))
    result = align_angles(ref, att)
    assert result.frame_pairs == ((10, 40), (20, 80))
    assert result.raw_cost_deg == 4
    assert result.mean_path_cost_deg == 2


def test_dtw_tie_policy_is_deterministic():
    seq = tuple(AngleSample(i, i * 100, (45,)) for i in range(3))
    assert align_angles(seq, seq).frame_pairs == ((0, 0), (1, 1), (2, 2))


@pytest.mark.parametrize(
    "bad",
    [
        (),
        (AngleSample(0, 0, (float("nan"),)),),
        (AngleSample(0, 0, None),),
        (AngleSample(0, 0, (45,)), AngleSample(1, 0, (45,))),
        tuple(AngleSample(i, i * 10, (45,)) for i in range(301)),
    ],
)
def test_dtw_rejects_empty_missing_nonfinite_time_ties_and_oversize(bad):
    with pytest.raises(ValueError):
        align_angles(bad, (AngleSample(0, 0, (45,)),))


@pytest.mark.parametrize("mode", ["missing", "explicit_gap", "large_gap"])
def test_missing_observation_never_becomes_a_zero_pause(mode):
    seq = list(fixture("angle_paused_106.json"))
    if mode == "missing":
        seq[30] = replace(seq[30], angles_deg=None)
    elif mode == "explicit_gap":
        seq[30] = replace(seq[30], continuous_from_previous=False)
    else:
        seq = [replace(s, t_ms=s.t_ms + (1000 if i >= 30 else 0)) for i, s in enumerate(seq)]
    result = measure_angle_holds(seq, (81,))
    assert result.status == "UNAVAILABLE"
    assert result.longest_ms is None
    if mode != "large_gap":
        with pytest.raises(ValueError):
            align_angles(seq, fixture("angle_reference_61.json"))


def test_irregular_original_time_not_nominal_fps_or_sample_count():
    values = [
        (0, 0),
        (100, 15),
        (200, 45),
        (400, 45),
        (600, 45),
        (800, 45),
        (900, 75),
        (1000, 90),
        (1100, 45),
        (1200, 0),
    ]
    seq = tuple(AngleSample(i * 3, t, (a,)) for i, (t, a) in enumerate(values))
    result = measure_angle_holds(seq, (90,))
    assert result.longest_ms == 600
    assert result.intervals[0].start_frame_id == 6
    assert result.intervals[0].end_frame_id == 15


def test_endpoint_rest_and_no_movement_are_not_interior_pause():
    seq = fixture("angle_reference_61.json")
    extended = (AngleSample(0, 0, (0,)), AngleSample(1, 200, (0,))) + tuple(
        replace(s, frame_id=s.frame_id + 2, t_ms=s.t_ms + 400) for s in seq
    )
    assert measure_angle_holds(extended, (81,)).longest_ms == 0
    still = tuple(AngleSample(i, i * 100, (0,)) for i in range(20))
    assert measure_angle_holds(still, (81,)).reason == "NO_ACTIVE_MOVEMENT"


@pytest.mark.parametrize(
    "excursion,config",
    [
        ((0,), PauseConfig()),
        ((90, 90), PauseConfig()),
        ((81,), PauseConfig(min_hold_ms=-1)),
        ((81,), PauseConfig(interior_low=float("nan"))),
    ],
)
def test_invalid_pause_configuration_rejected(excursion, config):
    with pytest.raises(ValueError):
        measure_angle_holds(fixture("angle_reference_61.json"), excursion, config)


def test_multiple_holds_return_all_intervals_and_longest_not_sum():
    values = [0, 15, 30, 30, 30, 30, 60, 60, 60, 60, 60, 90, 45, 0]
    seq = tuple(AngleSample(i, i * 100, (a,)) for i, a in enumerate(values))
    result = measure_angle_holds(seq, (90,))
    assert [hold.duration_ms for hold in result.intervals] == [300, 400]
    assert result.longest_ms == 400


def test_bilateral_hold_requires_both_channels_slow():
    values = [
        (0, 0),
        (15, 15),
        (45, 30),
        (45, 36),
        (45, 42),
        (45, 48),
        (45, 54),
        (75, 75),
        (90, 90),
        (45, 45),
        (0, 0),
    ]
    seq = tuple(AngleSample(i, i * 100, a) for i, a in enumerate(values))
    assert measure_angle_holds(seq, (90, 90)).longest_ms == 0


def test_small_jitter_can_qualify_but_short_hold_does_not():
    values = [0, 15, 45, 45.2, 45.0, 45.2, 45, 75, 90, 45, 0]
    seq = tuple(AngleSample(i, i * 100, (a,)) for i, a in enumerate(values))
    assert measure_angle_holds(seq, (90,)).longest_ms == 400
    assert measure_angle_holds(seq, (90,), PauseConfig(min_hold_ms=500)).longest_ms == 0


def test_channel_mismatch_and_invalid_ids_rejected():
    with pytest.raises(ValueError):
        align_angles((AngleSample(0, 0, (45,)),), (AngleSample(0, 0, (45, 45)),))
    with pytest.raises(ValueError):
        measure_angle_holds((AngleSample(-1, 0, (45,)),), (90,))
