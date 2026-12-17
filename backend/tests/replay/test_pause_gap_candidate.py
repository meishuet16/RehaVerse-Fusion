"""Isolated tests for the experimental gap policy."""

from dataclasses import replace

import pytest

from app.replay.angle_inputs import AngleSample
from app.replay.pause_gap_candidate import GapConfig, measure_gap_candidate


def sequence():
    return tuple(
        AngleSample(
            i * 2, i * 25, (min(i * 2.5, 45.0) if i < 40 else 45.0 if i < 80 else 45.0 - (i - 80) * 2.25,)
        )
        for i in range(100)
    )


def masked(samples, indices):
    return tuple(replace(s, angles_deg=None) if i in indices else s for i, s in enumerate(samples))


def test_observed_and_estimated_are_separate_and_original_is_unchanged():
    samples = sequence()
    ids = tuple(s.frame_id for s in samples)
    observed = measure_gap_candidate(samples, ids, (90,))
    assert observed.status == "MEASURED" and observed.duration_ms > 900
    missing = masked(samples, {60})
    result = measure_gap_candidate(missing, ids, (90,))
    assert result.status == "ESTIMATED"
    assert result.observed_fraction == 0.99
    assert result.estimates[0].frame_id == ids[60]
    assert result.estimates[0].method == "CONSTANT"
    assert any(h.estimated for h in result.holds)
    assert missing[60].angles_deg is None


def test_linear_uses_original_timestamps():
    samples = list(sequence())
    samples[10] = replace(samples[10], t_ms=260, angles_deg=None)
    result = measure_gap_candidate(samples, tuple(s.frame_id for s in samples), (90,))
    assert result.estimates[0].method == "LINEAR"
    assert result.estimates[0].angles_deg == pytest.approx((26,))


def test_no_inferred_slots_or_extrapolation():
    samples = sequence()
    ids = tuple(s.frame_id for s in samples)
    missing = masked(samples, {0, 99})
    result = measure_gap_candidate(missing, ids, (90,))
    assert result.duration_ms is None and result.unresolved_ids == (ids[0], ids[-1])
    absent = samples[:60] + samples[61:]
    result = measure_gap_candidate(absent, ids, (90,))
    assert result.duration_ms is None and result.unresolved_ids == (ids[60],)
    assert not result.estimates


def test_coverage_and_consecutive_gap_boundaries():
    samples = sequence()
    ids = tuple(s.frame_id for s in samples)
    assert measure_gap_candidate(masked(samples, set(range(21))), ids, (90,)).reason == "LOW_COVERAGE"
    result = measure_gap_candidate(masked(samples, set(range(50, 55))), ids, (90,))
    assert result.duration_ms is None and len(result.unresolved_ids) == 5
    assert not result.estimates
    result = measure_gap_candidate(masked(samples, set(range(50, 54))), ids, (90,), GapConfig(max_gap_ms=150))
    assert result.status == "ESTIMATED"


def test_time_limit_and_discontinuity_prevent_reconstruction():
    samples = list(masked(sequence(), {60}))
    ids = tuple(s.frame_id for s in samples)
    assert measure_gap_candidate(samples, ids, (90,), GapConfig(max_gap_ms=40)).duration_ms is None
    samples[61] = replace(samples[61], continuous_from_previous=False)
    result = measure_gap_candidate(samples, ids, (90,))
    assert result.duration_ms is None and not result.estimates


def test_inconsistent_surroundings_and_invalid_inputs():
    samples = list(masked(sequence(), {60}))
    ids = tuple(s.frame_id for s in samples)
    samples[59] = replace(samples[59], angles_deg=(35,))
    assert not measure_gap_candidate(samples, ids, (90,)).estimates
    with pytest.raises(ValueError):
        measure_gap_candidate(samples, ids[::-1], (90,))
    with pytest.raises(ValueError):
        GapConfig(max_gap_ms=float("nan"))


def test_hidden_motion_cannot_be_detected_from_equal_endpoints():
    samples = list(masked(sequence(), {60}))
    result = measure_gap_candidate(samples, tuple(s.frame_id for s in samples), (90,))
    # The estimate is explicitly uncertain even when the hidden motion is unknowable.
    assert result.status == "ESTIMATED"
    assert any(hold.estimated for hold in result.holds)


def test_large_neighbour_interval_blocks_estimation():
    samples = list(masked(sequence(), {60}))
    for i in range(59, len(samples)):
        samples[i] = replace(samples[i], t_ms=samples[i].t_ms + 100)
    result = measure_gap_candidate(
        samples, tuple(s.frame_id for s in samples), (90,), GapConfig(max_gap_ms=100)
    )
    assert not result.estimates and result.duration_ms is None


def test_experiment_is_deterministic_and_preserves_failures():
    from app.replay.pause_gap_experiment import run

    first = run()
    assert first == run()
    rows = [r for r in first["cases"] if r["split"] == "evaluation"]
    assert {r["exercise"] for r in rows} == {"FORWARD_ARM_RAISE", "SHOULDER_ABDUCTION"}
    assert any(r["false_pause"] for r in rows if r["scenario"] == "hidden_motion")
    assert any(r["status"] == "PARTIAL" for r in rows)
    assert all(
        r["duration_ms"] is None
        for r in rows
        if r["scenario"] == "coverage_below_80" and r["algorithm"].startswith("gap_")
    )
