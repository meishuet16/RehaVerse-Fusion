"""Replay projection keeps source identities and never fills an unobserved frame."""

import pytest

from app.contracts.models import Landmark, PoseFrame, PoseSequence, SequenceSource
from app.perception.config import CrispConfig, FeatureConfig, FuzzyConfig, QualityConfig
from app.perception.projection import ProjectionProfile, project_sequence


def profile(**overrides):
    settings = dict(
        version="synthetic-v1",
        origin=(0, 0, 0),
        horizontal=(1, 0, 0),
        vertical=(0, 1, 0),
        left=-1,
        right=1,
        bottom=-1,
        top=1,
    )
    return ProjectionProfile(**(settings | overrides))


def sequence():
    return PoseSequence(
        source=SequenceSource.SYNTHETIC,
        coordinate_space="WORLD_M",
        frames=[
            PoseFrame(
                frame_index=3,
                t_ms=0,
                detected=True,
                landmarks=[
                    Landmark(id=11, x=-0.5, y=0.5, z=0, visibility=1),
                    Landmark(id=12, x=0.5, y=0.5, z=0, visibility=1),
                ],
            ),
            PoseFrame(frame_index=9, t_ms=40, detected=False, landmarks=[]),
        ],
    )


def test_fixed_projection_mirror_and_missing_frames():
    rows = project_sequence(sequence(), [True, False], [False, False], profile())
    assert rows[0]["points"] == [
        {"id": 11, "x": 25, "y": 25, "usable": True},
        {"id": 12, "x": 75, "y": 25, "usable": True},
    ]
    assert rows[1] == {
        "frameId": 9,
        "tMs": 40,
        "points": [],
        "usable": False,
        "continuousFromPrevious": False,
    }
    mirrored = project_sequence(sequence(), [True, False], [False, False], profile(mirrored=True))
    assert [p["x"] for p in mirrored[0]["points"]] == [75, 25]


def test_projection_rejects_invalid_calibration_and_mask():
    with pytest.raises(ValueError):
        profile(vertical=(1, 0, 0))
    with pytest.raises(ValueError):
        project_sequence(sequence(), [True], [False], profile())


def test_invalid_calibration_and_rule_configuration_is_rejected():
    with pytest.raises(ValueError):
        QualityConfig(nominal_fps=float("nan"))
    with pytest.raises(ValueError):
        FeatureConfig(active_sides=("LEFT", "LEFT"))
    with pytest.raises(ValueError):
        FuzzyConfig(output_low_boundary=80, output_high_boundary=20)
    with pytest.raises(ValueError):
        CrispConfig(range_threshold_deg=float("nan"))
