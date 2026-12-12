"""Adapter and target-join tests. All inputs are synthetic (development only)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from datasets import synthetic
from datasets.base import AccessStatus, DatasetUnavailableError, LabelKind
from datasets.kimore import KIMOREAdapter
from datasets.reasons import ExclusionReason
from datasets.targets import TargetRow, join_targets
from datasets.uiprmd import KINECT_POSITION_LAYOUT, UIPRMDAdapter


def test_kimore_is_access_pending_and_never_parses(tmp_path):
    (tmp_path / "raw" / "kimore").mkdir(parents=True)
    (tmp_path / "raw" / "kimore" / "anything.csv").write_text("1,2,3\n")
    adapter = KIMOREAdapter()
    assert adapter.access_status(tmp_path) is AccessStatus.ACCESS_PENDING
    with pytest.raises(DatasetUnavailableError, match="ACCESS_PENDING"):
        adapter.load(tmp_path)


def test_uiprmd_missing_root_is_not_found(tmp_path):
    adapter = UIPRMDAdapter()
    assert adapter.access_status(tmp_path) is AccessStatus.NOT_FOUND
    with pytest.raises(DatasetUnavailableError, match="NOT_FOUND"):
        adapter.load(tmp_path)


def test_uiprmd_parses_documented_segmented_m07_positions(tmp_path):
    raw = synthetic.write_uiprmd_tree(tmp_path / "raw" / "uiprmd", subjects=2, episodes=2, frames=12)
    # files outside the task are ignored, not parsed
    (raw / "Segmented Movements" / "Kinect" / "Positions" / "m01_s01_e01_positions.txt").write_text("1\n")
    (raw / "Segmented Movements" / "Kinect" / "Positions" / "m07_s01_positions.txt").write_text("1\n")
    vicon = raw / "Segmented Movements" / "Vicon" / "Positions"
    vicon.mkdir(parents=True)
    (vicon / "m07_s01_e01_positions.txt").write_text("1\n")

    result = UIPRMDAdapter().load(tmp_path)
    assert result.failures == []
    assert result.ignored_files == 3
    assert len(result.recordings) == 2 * 2 * 2
    labels = sorted(r.label for r in result.recordings)
    assert labels == [0] * 4 + [1] * 4
    rec = result.recordings[0]
    assert rec.data.shape == (12, KINECT_POSITION_LAYOUT.width)
    assert rec.label_kind is LabelKind.BINARY_CORRECT
    assert rec.sample_rate_hz == 30.0 and rec.exercise_id == "m07"
    assert len({r.recording_key for r in result.recordings}) == len(result.recordings)
    assert len({r.subject_key for r in result.recordings}) == 2


def test_uiprmd_label_conflict_empty_and_malformed_files(tmp_path):
    raw = tmp_path / "raw" / "uiprmd"
    ok = raw / "Segmented Movements" / "Kinect" / "Positions"
    ok.mkdir(parents=True)
    (ok / "m07_s01_e01_positions_inc.txt").write_text("1,2\n")  # _inc outside an Incorrect folder
    (ok / "m07_s01_e02_positions.txt").write_text("")
    (ok / "m07_s01_e03_positions.txt").write_text("1,abc\n")
    result = UIPRMDAdapter().load(tmp_path)
    reasons = sorted(f.reason for f in result.failures)
    assert reasons == sorted(
        [ExclusionReason.LABEL_PATH_CONFLICT, ExclusionReason.EMPTY_FILE, ExclusionReason.MALFORMED_FILE]
    )
    assert result.recordings == []


def _kimore_like(subject: str, exercise: str = "Es1", key: str | None = None):
    rec = synthetic.make_recordings(
        n_subjects=1, per_subject=1, label_kind=LabelKind.CTS, exercise_id=exercise
    )[0]
    from dataclasses import replace

    return replace(rec, recording_key=key or f"{subject}_{exercise}", source_subject_id=subject, label=None)


def test_join_accepts_one_recording_one_row():
    result = join_targets([_kimore_like("a")], [TargetRow("a", "Es1", "35.5", "r1")], "Es1")
    assert result.exclusions == [] and result.joined[0].label == 35.5


@pytest.mark.parametrize(
    ("rows", "reason"),
    [
        ([], ExclusionReason.MISSING_TARGET),
        ([TargetRow("a", "Es1", "", "r1")], ExclusionReason.MISSING_TARGET),
        ([TargetRow("a", "Es1", "n/a", "r1")], ExclusionReason.MISSING_TARGET),
        ([TargetRow("a", "Es1", math.nan, "r1")], ExclusionReason.NONFINITE_TARGET),
        (
            [TargetRow("a", "Es1", 10, "r1"), TargetRow("a", "Es1", 10.0, "r2")],
            ExclusionReason.DUPLICATE_LABEL,
        ),
        (
            [TargetRow("a", "Es1", 10, "r1"), TargetRow("a", "Es1", 12, "r2")],
            ExclusionReason.CONFLICTING_LABEL,
        ),
        ([TargetRow("a", "Es1", 99, "r1")], ExclusionReason.TARGET_OUT_OF_RANGE),
    ],
)
def test_join_rejects_bad_targets(rows, reason):
    result = join_targets([_kimore_like("a")], rows, "Es1", target_range=(0.0, 50.0))
    assert result.joined == []
    assert [e.reason for e in result.exclusions] == [reason]


def test_join_rejects_ambiguous_wrong_exercise_and_missing_subject():
    from dataclasses import replace

    recs = [
        _kimore_like("a", key="a1"),
        _kimore_like("a", key="a2"),
        _kimore_like("b", exercise="Es2"),
        replace(_kimore_like("c"), source_subject_id=None),
    ]
    rows = [TargetRow("a", "Es1", 5, "r1"), TargetRow("z", "Es1", 7, "r2"), TargetRow("b", "Es2", 1, "r3")]
    result = join_targets(recs, rows, "Es1")
    assert result.joined == []
    assert sorted(e.reason for e in result.exclusions) == sorted(
        [
            ExclusionReason.AMBIGUOUS_JOIN,
            ExclusionReason.AMBIGUOUS_JOIN,
            ExclusionReason.WRONG_EXERCISE,
            ExclusionReason.MISSING_SUBJECT,
        ]
    )
    assert result.unmatched_target_rows == 1  # subject z has a row but no recording


def test_synthetic_recordings_are_labelled_development_only():
    recs = synthetic.make_recordings(n_subjects=3, per_subject=2)
    assert all(r.is_synthetic and r.dataset == "SYNTHETIC_DEV" for r in recs)
    assert np.isfinite(recs[0].data).all()
