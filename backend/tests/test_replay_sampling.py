from dataclasses import replace

import pytest

from app.replay.angle_inputs import AngleSample
from app.replay.angle_track import AngleTrack
from app.replay.track_alignment import align_tracks, select_by_time


def track(count=800):
    return AngleTrack(
        # Nonuniform but continuously observed under the provisional 250 ms bound.
        tuple(AngleSample(i * 3, float(i * i / 8), (i % 100,)) for i in range(count)),
        ("LEFT",),
        "FORWARD_ARM_RAISE",
        "synthetic-v1",
        "test-profile",
    )


def test_timestamp_selection_endpoints_mapping_bound_and_repeatability():
    source = track()
    selected = select_by_time(source)
    assert 2 <= len(selected) <= 300
    assert selected[0] is source.samples[0]
    assert selected[-1] is source.samples[-1]
    assert len({s.frame_id for s in selected}) == len(selected)
    assert selected == select_by_time(source)
    assert selected != source.samples[: len(selected)]
    result = align_tracks(source, source)
    assert result.raw_cost_deg == 0
    assert result.frame_pairs == tuple((s.frame_id, s.frame_id) for s in selected)
    assert source.samples[-1].frame_id == 2397


def test_no_resampling_for_small_exact_fixture_and_duplicate_targets():
    small = track(61)
    assert select_by_time(small) is small.samples
    sparse_time = replace(
        track(4),
        samples=(
            AngleSample(0, 0, (0,)),
            AngleSample(1, 1, (0,)),
            AngleSample(2, 2, (0,)),
            AngleSample(3, 10000, (0,)),
        ),
    )
    with pytest.raises(ValueError, match="discontinuous"):
        select_by_time(sparse_time, 3)
    # Explicit test-only bound exercises selection, not default gap acceptance.
    assert select_by_time(sparse_time, 3, max_gap_ms=10000)[-1].frame_id == 3


@pytest.mark.parametrize("limit", [0, 1, 301, True])
def test_bad_selection_limit(limit):
    with pytest.raises(ValueError):
        select_by_time(track(3), limit)


def test_source_hard_limit_and_discontinuity_and_metadata():
    with pytest.raises(ValueError, match="10000"):
        select_by_time(track(10001))
    original = track(4)
    broken = replace(
        original,
        samples=original.samples[:2]
        + (replace(original.samples[2], continuous_from_previous=False),)
        + original.samples[3:],
    )
    with pytest.raises(ValueError, match="missing-data"):
        select_by_time(broken)
    with pytest.raises(ValueError, match="feature_version"):
        align_tracks(original, replace(original, feature_version="different"))
