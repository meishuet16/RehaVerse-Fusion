"""A3 uses fixed active side, original geometry and training-only references."""

import math

import pytest

from app.perception.m07 import Episode, compare_m07, kinect_geometry


def world_frames():
    frames = []
    for degrees in (0, 45, 90):
        points = [[0.0, 0.0, 0.0] for _ in range(22)]
        points[2] = [0, 1, 0]
        points[7] = [-1, 1, 0]
        points[11] = [1, 1, 0]
        radians = math.radians(degrees)
        points[8] = [-1 - math.sin(radians), 1 - math.cos(radians), 0]
        points[12] = [1, 0, 0]
        frames.append(points)
    return frames


def test_kinect_active_side_endpoints_and_percentiles():
    frames = world_frames()
    assert kinect_geometry(frames, "s07", vertical=(0, 1, 0)) == pytest.approx((81, 0))
    assert kinect_geometry(frames, "s01", vertical=(0, 1, 0)) == pytest.approx((0, 0))
    for frame in frames:
        for point in frame:
            point[:] = [v * 7 + 20 for v in point]
    assert kinect_geometry(frames, "s07", vertical=(0, 1, 0)) == pytest.approx((81, 0))


def test_missing_vertical_degenerate_and_unknown_subject():
    with pytest.raises(ValueError):
        kinect_geometry(world_frames(), "s07", vertical=(0, 0, 0))
    with pytest.raises(ValueError):
        kinect_geometry(world_frames(), "unknown", vertical=(0, 1, 0))
    frames = world_frames()
    frames[0][8] = frames[0][7].copy()
    assert kinect_geometry(frames, "s07", vertical=(0, 1, 0)) is None


def test_reference_and_prediction_ignore_inactive_arm():
    episodes = [
        Episode("a", "s01", 0, 0, 170, 90, 0),
        Episode("b", "s07", 1, 0, 90, 0, 0),
        Episode("c", "s07", 1, 1, 60, 180, 0),
    ]
    summary, rows = compare_m07(episodes)
    row = next(r for r in rows if r["key"] == "c")
    assert row["reference"] == "a"
    assert row["range_deficit_deg"] == 30
    assert row["fuzzy"] == "MEDIUM"
    assert summary["overall"]["assessed"] == 3
    # A change in held-out data cannot affect that fold's training reference.
    modified = [*episodes[:2], Episode("c", "s07", 1, 1, 0, 0, 0)]
    _, updated = compare_m07(modified)
    assert next(r for r in updated if r["key"] == "c")["reference"] == "a"


def test_missing_inactive_side_is_allowed_but_unknown_side_abstains():
    assert Episode("x", "s01", 0, 0, None, 80, 2).study_geometry() == (80, 2)
    assert Episode("x", "unmapped", 0, 0, 80, 90, 2).study_geometry() is None
    with pytest.raises(ValueError):
        Episode("x", "s07", 0, 0, 80, 90, 2, active_side="RIGHT").study_geometry()


def test_subject_leakage_rejected_and_missing_geometry_reported():
    with pytest.raises(ValueError):
        compare_m07([Episode("a", "s01", 0, 0, 0, 90, 0), Episode("b", "s01", 1, 1, 0, 30, 0)])
    summary, rows = compare_m07(
        [
            Episode("a", "s01", 0, 0, 0, 90, 0),
            Episode("b", "s07", 1, 0, 90, 0, 0),
            Episode("c", "s07", 1, 1, None, 180, 0),
        ]
    )
    assert summary["overall"]["attempted"] == 3
    assert summary["overall"]["assessed"] == 2
    assert rows[-1]["fuzzy"] is None
