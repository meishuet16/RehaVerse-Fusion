from dataclasses import replace

import pytest

from app.replay.angle_dtw import align_angles
from app.replay.angle_inputs import AngleSample
from app.replay.angle_pause import PauseConfig, measure_angle_holds
from app.replay.angle_track import AngleTrack
from app.replay.track_pause import ReferenceExcursions, measure_track_holds

from .annotations import ASCENDING_HOLD_DURATION_MS, ASCENDING_HOLD_END_MS, ASCENDING_HOLD_START_MS
from .helpers import load_synthetic_angles


def samples(values):
    return tuple(AngleSample(10 + i * 7, t, (a,)) for i, (t, a) in enumerate(values))


def test_prior_annotation_error_and_canonical_duration_are_not_dtw_time():
    reference = load_synthetic_angles("angle_reference_61.json").samples
    attempt = load_synthetic_angles("angle_paused_106.json").samples
    # Annotation constants imported before invoking either algorithm.
    result = measure_angle_holds(attempt, (81,))
    assert result.duration_ms == result.longest_ms == ASCENDING_HOLD_DURATION_MS
    assert result.longest_interval.start_ms == ASCENDING_HOLD_START_MS
    assert result.longest_interval.end_ms == ASCENDING_HOLD_END_MS
    assert result.duration_ms - ASCENDING_HOLD_DURATION_MS == 0
    assert abs(result.duration_ms - ASCENDING_HOLD_DURATION_MS) == 0
    assert 1000 <= result.duration_ms <= 2000  # synthetic window check only, not real-camera A4
    assert measure_angle_holds(reference, (81,)).duration_ms == 0
    assert align_angles(reference, attempt).raw_cost_deg == 0
    assert result.config.config_version == "p4-internal-pause-config-v1"


@pytest.mark.parametrize("gap_kind", ["missing", "explicit", "long"])
def test_gap_splits_observed_candidates_and_withholds_total(gap_kind):
    seq = samples(
        [
            (0, 0),
            (100, 30),
            (250, 30),
            (400, 30),
            (500, 45),
            (600, 60),
            (750, 60),
            (900, 60),
            (1000, 90),
            (1100, 0),
        ]
    )
    if gap_kind == "missing":
        seq = seq[:4] + (replace(seq[4], angles_deg=None),) + seq[5:]
    elif gap_kind == "explicit":
        seq = seq[:5] + (replace(seq[5], continuous_from_previous=False),) + seq[6:]
    else:
        seq = tuple(replace(s, t_ms=s.t_ms + (1000 if i >= 5 else 0)) for i, s in enumerate(seq))
    result = measure_angle_holds(seq, (90,))
    assert result.status == "UNAVAILABLE" and result.duration_ms is None
    assert [interval.duration_ms for interval in result.intervals] == [300, 300]
    assert result.longest_interval is None  # partial candidates are not a complete measurement
    assert result.reason_codes


def test_equal_longest_intervals_choose_earliest_original_time():
    seq = samples(
        [(0, 0), (100, 30), (250, 30), (400, 30), (500, 60), (650, 60), (800, 60), (900, 90), (1000, 0)]
    )
    result = measure_angle_holds(seq, (90,))
    assert [interval.duration_ms for interval in result.intervals] == [300, 300]
    assert result.longest_interval.start_frame_id == seq[1].frame_id
    assert result.longest_interval.start_ms == 100


def setup_track():
    data = load_synthetic_angles("angle_paused_106.json", bilateral=True)
    track = AngleTrack(data.samples, data.active_sides, "FORWARD_ARM_RAISE", "synthetic", "test-profile")
    ref = ReferenceExcursions(
        data.active_sides, (81, 81), track.exercise, track.feature_version, track.coordinate_profile
    )
    return track, ref


def test_supplied_active_side_reference_and_mask_do_not_create_new_geometry():
    track, ref = setup_track()
    result = measure_track_holds(track, ref, (True,) * 106, quality_status="ASSESSABLE")
    assert result.duration_ms == 1500
    masked = (True,) * 30 + (False,) + (True,) * 75
    result = measure_track_holds(track, ref, masked, quality_status="ASSESSABLE")
    assert result.duration_ms is None and result.reason == "MISSING_OBSERVATIONS"
    assert track.samples[30].angles_deg == (45, 45)


@pytest.mark.parametrize(
    "status,reason", [("UNASSESSABLE", "QUALITY_GATE_REJECTED"), ("UNKNOWN", "QUALITY_UNAVAILABLE")]
)
def test_failed_or_absent_external_gate_prevents_inference(monkeypatch, status, reason):
    track, ref = setup_track()

    def must_not_run(*args):
        pytest.fail("pause inference called despite rejected gate")

    monkeypatch.setattr("app.replay.track_pause.measure_angle_holds", must_not_run)
    result = measure_track_holds(track, ref, (True,) * 106, quality_status=status)
    assert result.duration_ms is None and result.reason == reason


@pytest.mark.parametrize(
    "change",
    [
        {"active_sides": ("RIGHT", "LEFT")},
        {"feature_version": "other"},
        {"coordinate_profile": "other"},
        {"exercise": "SHOULDER_ABDUCTION"},
    ],
)
def test_incompatible_reference_is_unavailable(change):
    track, ref = setup_track()
    result = measure_track_holds(track, replace(ref, **change), (True,) * 106, quality_status="ASSESSABLE")
    assert result.reason == "INCOMPATIBLE_REFERENCE" and result.duration_ms is None


@pytest.mark.parametrize("excursions", [(0, 81), (-1, 81), (float("nan"), 81), (81,), (float("inf"), 81)])
def test_bad_reference_not_zero_imputed(excursions):
    track, ref = setup_track()
    result = measure_track_holds(
        track, replace(ref, excursions_deg=excursions), (True,) * 106, quality_status="ASSESSABLE"
    )
    assert result.status == "UNAVAILABLE" and result.duration_ms is None


def test_mask_and_insufficient_motion_minimum_are_explicit():
    track, ref = setup_track()
    assert (
        measure_track_holds(track, ref, (True,), quality_status="ASSESSABLE").reason == "MASK_LENGTH_MISMATCH"
    )
    low_motion = samples([(0, 0), (100, 4), (200, 8), (300, 0)])
    assert measure_angle_holds(low_motion, (90,)).reason == "NO_ACTIVE_MOVEMENT"
    assert (
        measure_angle_holds(track.samples, (81, 81), PauseConfig(min_observed_samples=200)).reason
        == "INSUFFICIENT_DATA"
    )


def test_first_valid_origin_with_initial_missing_remains_diagnostic_only():
    seq = (AngleSample(5, 0, None),) + samples(
        [(100, 80), (200, 120), (400, 120), (600, 120), (700, 170), (800, 80)]
    )
    result = measure_angle_holds(seq, (90,))
    assert result.duration_ms is None and result.status == "UNAVAILABLE"
    assert len(result.intervals) == 1
    assert (result.intervals[0].start_ms, result.intervals[0].end_ms) == (200, 600)


@pytest.mark.parametrize(
    "config",
    [
        PauseConfig(config_version="unknown"),
        PauseConfig(min_active_fraction=0),
        PauseConfig(min_observed_samples=True),
    ],
)
def test_invalid_version_and_coverage_config_rejected(config):
    with pytest.raises(ValueError):
        measure_angle_holds(load_synthetic_angles("angle_reference_61.json").samples, (81,), config)
