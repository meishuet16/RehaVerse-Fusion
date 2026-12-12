import math
from dataclasses import FrozenInstanceError, replace

import pytest

from app.replay.angle_dtw import DtwConfig, align_angles
from app.replay.angle_inputs import AngleSample
from app.replay.angle_track import AngleTrack
from app.replay.track_alignment import align_tracks, select_by_time

from .helpers import load_synthetic_angles


def track(samples):
    return AngleTrack(tuple(samples), ("LEFT",), "FORWARD_ARM_RAISE", "synthetic-v1", "synthetic-profile")


def test_hand_computed_asymmetric_matrix_and_normalized_path():
    # Local distances: [[0,5,10],[10,5,0]]. Cumulative rows: [0,5,15], [10,5,5].
    reference = (AngleSample(10, 0, (0,)), AngleSample(90, 100, (10,)))
    attempt = (AngleSample(20, 0, (0,)), AngleSample(40, 40.125, (5,)), AngleSample(99, 180, (10,)))
    result = align_angles(reference, attempt)
    assert result.frame_pairs == ((10, 20), (10, 40), (90, 99))
    assert result.raw_cost_deg == 5
    assert result.mean_path_cost_deg == pytest.approx(5 / 3)
    assert math.isfinite(result.mean_path_cost_deg) and result.mean_path_cost_deg >= 0
    assert attempt[1].t_ms == 40.125


def test_exact_appendix_b_self_and_paused_no_sampling_or_mutation():
    reference = load_synthetic_angles("angle_reference_61.json").samples
    paused = load_synthetic_angles("angle_paused_106.json").samples
    before = (reference, paused)
    self_result = align_angles(reference, reference)
    result = align_angles(reference, paused)
    assert self_result.raw_cost_deg == self_result.mean_path_cost_deg == 0
    assert result.raw_cost_deg == result.mean_path_cost_deg == 0
    assert result.frame_pairs[0] == (0, 0) and result.frame_pairs[-1] == (60, 105)
    assert sum(r == 15 for r, _ in result.frame_pairs) == 46
    assert len(result.frame_pairs) == 106
    assert (reference, paused) == before
    assert result.config.config_version == "p4-internal-dtw-config-v2"
    with pytest.raises(FrozenInstanceError):
        result.config.missing_policy = "exclude"


def test_explicit_exclusion_retains_sparse_ids_and_gaps_not_fake_points():
    source = track(
        [
            AngleSample(10, 0, (0,)),
            AngleSample(55, 40, None),
            AngleSample(99, 90.25, (45,)),
            AngleSample(150, 170, (90,), False),
        ]
    )
    target = track([AngleSample(7, 0, (0,)), AngleSample(80, 100, (45,)), AngleSample(400, 180, (90,))])
    with pytest.raises(ValueError, match="missing-data"):
        align_tracks(source, target)
    config = DtwConfig(missing_policy="exclude")
    result = align_tracks(source, target, config)
    assert result.frame_pairs == ((10, 7), (99, 80), (150, 400))
    assert result.excluded_reference_ids == (55,)
    assert result.reference_gap_before_ids == (99, 150)
    assert source.samples[1].angles_deg is None and source.samples[2].t_ms == 90.25
    assert result.config is config


def test_leading_trailing_missing_preserve_usable_endpoints_only():
    source = track(
        [
            AngleSample(5, 0, None),
            AngleSample(10, 50, (0,)),
            AngleSample(20, 100, (90,)),
            AngleSample(50, 200, None),
        ]
    )
    result = align_tracks(source, source, DtwConfig(missing_policy="exclude"))
    assert result.frame_pairs == ((10, 10), (20, 20))
    assert result.excluded_reference_ids == result.excluded_attempt_ids == (5, 50)
    assert result.reference_gap_before_ids == (10,)
    assert source.samples[0].t_ms == 0 and source.samples[-1].t_ms == 200


def test_timestamp_selection_path_covers_selected_positions_in_valid_dp_steps():
    source = track(AngleSample(i * 7, float(i * i / 4), (i % 100,)) for i in range(500))
    selected = select_by_time(source)
    result = align_tracks(source, source)
    index = {sample.frame_id: i for i, sample in enumerate(selected)}
    assert {a for a, _ in result.frame_pairs} == set(index)
    assert {b for _, b in result.frame_pairs} == set(index)
    for a, b in zip(result.frame_pairs, result.frame_pairs[1:], strict=False):
        assert (index[b[0]] - index[a[0]], index[b[1]] - index[a[1]]) in {(1, 0), (0, 1), (1, 1)}
    assert len(selected) <= 300


def test_duplicate_nearest_selections_deduplicated_without_interpolation():
    source = track(
        [
            AngleSample(10, 0, (0,)),
            AngleSample(20, 1, (10,)),
            AngleSample(30, 2, (20,)),
            AngleSample(40, 3, (30,)),
            AngleSample(50, 10000, (90,)),
        ]
    )
    with pytest.raises(ValueError, match="discontinuous"):
        select_by_time(source, 4)
    selected = select_by_time(source, 4, max_gap_ms=10000)
    assert len(selected) == 3  # second interior target selects the final endpoint again
    assert tuple(s.frame_id for s in selected) == (10, 40, 50)
    assert all(any(s is original for original in source.samples) for s in selected)


@pytest.mark.parametrize(
    "samples",
    [
        [AngleSample(10, 0, None), AngleSample(20, 100, None)],
        [AngleSample(10, 0, (0,))],
    ],
)
def test_insufficient_usable_track_rejected(samples):
    source = track(samples)
    with pytest.raises(ValueError, match="insufficient usable"):
        align_tracks(source, source, DtwConfig(missing_policy="exclude"))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_selected_samples": 301},
        {"max_selected_samples": True},
        {"max_source_samples": 10001},
        {"missing_policy": "impute"},
        {"config_version": "unknown"},
    ],
)
def test_invalid_config_cannot_expand_hard_bounds(kwargs):
    with pytest.raises(ValueError):
        DtwConfig(**kwargs)


def test_configured_caps_and_metadata_incompatibility():
    source = track([AngleSample(0, 0, (0,)), AngleSample(1, 100, (45,)), AngleSample(2, 200, (90,))])
    with pytest.raises(ValueError, match="source limit"):
        align_tracks(source, source, DtwConfig(max_source_samples=2))
    with pytest.raises(ValueError, match="limit is 2"):
        align_angles(source.samples, source.samples, DtwConfig(max_selected_samples=2))
    for field, value in [
        ("exercise", "SHOULDER_ABDUCTION"),
        ("feature_version", "other"),
        ("active_sides", ("RIGHT",)),
        ("coordinate_profile", "other"),
    ]:
        with pytest.raises(ValueError, match="incompatible"):
            align_tracks(source, replace(source, **{field: value}))
