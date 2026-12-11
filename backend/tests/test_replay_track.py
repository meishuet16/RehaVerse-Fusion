from dataclasses import replace

import pytest

from app.replay.angle_inputs import AngleSample
from app.replay.angle_track import AngleTrack, require_compatible


def track():
    return AngleTrack(
        (AngleSample(10, 0, (0,)), AngleSample(25, 90, (45,))),
        ("LEFT",),
        "FORWARD_ARM_RAISE",
        "synthetic-v1",
        "synthetic-profile",
    )


def test_sparse_ids_are_values_not_mask_offsets():
    original = track()
    assert original.position_to_frame_id == (10, 25)
    require_compatible(original, original)
    assert original.samples[1].t_ms == 90


@pytest.mark.parametrize(
    "change",
    [
        dict(exercise="UNKNOWN"),
        dict(active_sides=("RIGHT", "LEFT")),
        dict(feature_version=""),
        dict(coordinate_profile=""),
        dict(active_sides=("LEFT", "RIGHT")),
    ],
)
def test_invalid_metadata(change):
    with pytest.raises(ValueError):
        replace(track(), **change)


@pytest.mark.parametrize(
    "change",
    [
        dict(exercise="SHOULDER_ABDUCTION"),
        dict(active_sides=("RIGHT",)),
        dict(feature_version="v2"),
        dict(coordinate_profile="profile2"),
    ],
)
def test_incompatible_track(change):
    with pytest.raises(ValueError, match="incompatible"):
        require_compatible(track(), replace(track(), **change))
