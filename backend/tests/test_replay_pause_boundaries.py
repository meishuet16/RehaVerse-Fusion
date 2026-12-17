from dataclasses import replace

import pytest

from app.replay.angle_inputs import AngleSample
from app.replay.angle_pause import PauseConfig, measure_angle_holds


def samples(values):
    return tuple(AngleSample(i, t, (a,)) for i, (t, a) in enumerate(values))


@pytest.mark.parametrize("duration,expected", [(299.999, 0), (300, 300), (300.001, 300.001)])
def test_minimum_duration_inclusive_without_rounding(duration, expected):
    seq = samples(
        [(0, 0), (100, 45), (250, 45), (100 + duration, 45), (200 + duration, 90), (300 + duration, 0)]
    )
    result = measure_angle_holds(seq, (90,))
    assert result.longest_ms == pytest.approx(expected)


@pytest.mark.parametrize("gap,available", [(250, True), (250.001, False)])
def test_gap_threshold_inclusive(gap, available):
    seq = samples([(0, 0), (100, 45), (100 + gap, 45), (300 + gap, 45), (400 + gap, 90), (500 + gap, 0)])
    result = measure_angle_holds(seq, (90,))
    assert (result.status == "MEASURED") == available
    assert available or result.longest_ms is None


def test_top_dwell_excluded_and_config_snapshot_retained():
    seq = samples([(0, 0), (100, 45), (200, 90), (400, 90), (600, 90), (700, 45), (800, 0)])
    config = PauseConfig(min_hold_ms=350)
    result = measure_angle_holds(seq, (90,), config)
    assert result.longest_ms == 0
    assert result.config is config


def test_all_missing_with_valid_reference_is_unavailable():
    seq = (AngleSample(10, 0, None), AngleSample(20, 100, None))
    result = measure_angle_holds(seq, (90,))
    assert result.reason == "MISSING_OBSERVATIONS"
    assert result.longest_ms is None


def test_slow_smooth_motion_ambiguity_is_visible_not_claimed_as_validated():
    # 5 deg/s is exactly the experimental velocity threshold. Known limitation:
    # this smoothly moving interior segment can be classified as a hold.
    seq = samples([(0, 0), (100, 30), (300, 31), (500, 32), (700, 33), (800, 90), (900, 0)])
    assert measure_angle_holds(seq, (90,)).longest_ms == 600
    missing = list(seq)
    missing[3] = replace(missing[3], angles_deg=None)
    assert measure_angle_holds(missing, (90,)).longest_ms is None
