"""Movement feature tests: hand-computed meanings on synthetic trajectories."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from datasets import synthetic
from features.movement import (
    SYNTHETIC_SCHEMA,
    UIPRMD_M07_SCHEMA,
    FeatureError,
    extract,
    feature_matrix,
    schema_for,
)


def _rec_with(joint0: np.ndarray, joint1: np.ndarray):
    rec = synthetic.make_recordings(n_subjects=1, per_subject=1)[0]
    frames = joint0.shape[0]
    data = np.zeros((frames, synthetic.LAYOUT.width))
    data[:, 0:3] = joint0
    data[:, 3:6] = joint1
    return replace(rec, data=data)


def test_schema_names_are_ordered_and_documented():
    names = SYNTHETIC_SCHEMA.names
    assert names == (
        "joint0.excursion",
        "joint0.path_length",
        "joint0.temporal_sd",
        "joint1.excursion",
        "joint1.path_length",
        "joint1.temporal_sd",
        "duration_s",
    )
    desc = UIPRMD_M07_SCHEMA.describe()
    assert desc["version"] == "feat-v1" and len(desc["features"]) == 13
    assert all(f["units"] in {"mm", "s"} for f in desc["features"])


def test_feature_values_match_hand_computation():
    # joint0 moves 3 mm along c0 then back; joint1 is still
    j0 = np.array([[0, 0, 0], [1, 0, 0], [3, 0, 0], [0, 0, 0]], dtype=float)
    j1 = np.ones((4, 3))
    feats = dict(zip(SYNTHETIC_SCHEMA.names, extract(_rec_with(j0, j1), SYNTHETIC_SCHEMA), strict=True))
    assert feats["joint0.excursion"] == 3.0
    assert feats["joint0.path_length"] == 1 + 2 + 3
    assert feats["joint0.temporal_sd"] == pytest.approx(np.sqrt(np.mean((j0[:, 0] - 1.0) ** 2)))
    assert feats["joint1.excursion"] == 0.0 and feats["joint1.path_length"] == 0.0
    assert feats["duration_s"] == 4 / 30


def test_features_do_not_depend_on_labels_ids_or_other_recordings():
    recs = synthetic.make_recordings(n_subjects=3, per_subject=2)
    base = feature_matrix(recs, SYNTHETIC_SCHEMA)
    relabelled = [
        replace(r, label=1 - r.label, recording_key="x" + r.recording_key, subject_key="y") for r in recs
    ]
    np.testing.assert_array_equal(base, feature_matrix(relabelled, SYNTHETIC_SCHEMA))
    np.testing.assert_array_equal(base[1:], feature_matrix(recs[1:], SYNTHETIC_SCHEMA))
    assert base.shape == (6, 7)


def test_missing_joint_nonfinite_and_unverified_dataset_raise():
    rec = synthetic.make_recordings(n_subjects=1, per_subject=1)[0]
    with pytest.raises(FeatureError, match="joint"):
        extract(rec, UIPRMD_M07_SCHEMA)
    bad = rec.data.copy()
    bad[0, 0] = np.nan
    with pytest.raises(FeatureError, match="non-finite"):
        extract(replace(rec, data=bad), SYNTHETIC_SCHEMA)
    with pytest.raises(FeatureError, match="KIMORE"):
        schema_for("KIMORE")
