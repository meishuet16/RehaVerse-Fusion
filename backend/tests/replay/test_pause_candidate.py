from dataclasses import replace

import pytest

from app.replay.angle_pause import DEFAULT_PAUSE_CONFIG, measure_angle_holds
from app.replay.pause_candidate import WindowConfig, candidate_pause
from app.replay.pause_candidate_experiment import run
from tests.replay.helpers import load_synthetic_angles


def test_candidate_preserves_appendix_original_endpoints_and_baseline_default():
    ref = load_synthetic_angles("angle_reference_61.json").samples
    attempt = load_synthetic_angles("angle_paused_106.json").samples
    before = tuple(attempt)
    assert candidate_pause(ref, (81,))["duration_ms"] == 0
    result = candidate_pause(attempt, (81,))
    assert result["duration_ms"] == 1500
    assert result["intervals"] == [{"start_id": 15, "end_id": 60, "start_ms": 500, "end_ms": 2000}]
    assert tuple(attempt) == before
    assert measure_angle_holds(attempt, (81,)).config == DEFAULT_PAUSE_CONFIG


@pytest.mark.parametrize("kind", ["missing", "explicit", "timestamp"])
def test_candidate_never_bridges_missing_original_observations(kind):
    samples = list(load_synthetic_angles("angle_paused_106.json").samples)
    if kind == "missing":
        samples[30] = replace(samples[30], angles_deg=None)
    elif kind == "explicit":
        samples[30] = replace(samples[30], continuous_from_previous=False)
    else:
        samples = [replace(s, t_ms=s.t_ms + (1000 if i >= 30 else 0)) for i, s in enumerate(samples)]
    result = candidate_pause(samples, (81,))
    assert result["status"] == "UNAVAILABLE" and result["duration_ms"] is None


@pytest.mark.parametrize(
    "kwargs",
    [{"window_ms": 0}, {"max_slope_deg_s": float("nan")}, {"max_source_samples": 5001}, {"version": "wrong"}],
)
def test_experimental_config_is_bounded(kwargs):
    with pytest.raises(ValueError):
        WindowConfig(**kwargs)


def test_benchmark_retains_known_failures_and_separate_synthetic_holdout():
    result = run()
    assert result["appendix"]["dtw_raw"] == 0
    rows = result["rows"]
    assert not any(r["seed"] == 41 for r in rows if r["group"] == "held-out-synthetic")
    known = next(r for r in rows if r["scenario"] == "historical_noise")
    assert known["baseline"]["duration_ms"] == 0
    assert known["baseline"]["absolute_error_ms"] == 1500
    assert any(r["baseline"]["false_pause"] for r in rows)
    assert result["summary"]["held-out-synthetic"]["candidate"]["missed_pauses"] > 0


def test_bound_window_candidate_discloses_400ms_hold_limitation():
    result = run()
    short = next(row for row in result["rows"] if row["scenario"] == "short_hold_window_limit")
    assert short["group"] == "posthoc-diagnostic"
    assert short["baseline"]["duration_ms"] == 400
    assert short["candidate"]["duration_ms"] == 0
