"""Movement feature tests: hand-computed meanings on synthetic trajectories."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from datasets import synthetic
from features.movement import (
    SYNTHETIC_SCHEMA,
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
    assert names[:5] == tuple("joint0:c0." + n for n in ("min", "max", "mean", "std", "excursion"))
    assert names[-1] == "duration_s"
    assert len(names) == 61 and SYNTHETIC_SCHEMA.describe()["version"] == "feat-v2"


def test_feature_values_match_hand_computation():
    # joint0 moves 3 mm along c0 then back; joint1 is still
    j0 = np.array([[0, 0, 0], [1, 0, 0], [3, 0, 0], [0, 0, 0]], dtype=float)
    j1 = np.ones((4, 3))
    feats = dict(zip(SYNTHETIC_SCHEMA.names, extract(_rec_with(j0, j1), SYNTHETIC_SCHEMA), strict=True))
    np.testing.assert_allclose(list(feats.values())[:5], [0, 3, 1, np.sqrt(1.5), 3])
    assert feats["joint1:c0.excursion"] == 0
    assert feats["duration_s"] == 3 / 30


def test_features_do_not_depend_on_labels_ids_or_other_recordings():
    recs = synthetic.make_recordings(n_subjects=3, per_subject=2)
    base = feature_matrix(recs, SYNTHETIC_SCHEMA)
    relabelled = [
        replace(r, label=1 - r.label, recording_key="x" + r.recording_key, subject_key="y") for r in recs
    ]
    np.testing.assert_array_equal(base, feature_matrix(relabelled, SYNTHETIC_SCHEMA))
    np.testing.assert_array_equal(base[1:], feature_matrix(recs[1:], SYNTHETIC_SCHEMA))
    assert base.shape == (6, 61)


def test_missing_joint_nonfinite_and_unverified_dataset_raise():
    rec = synthetic.make_recordings(n_subjects=1, per_subject=1)[0]
    with pytest.raises(FeatureError, match="channel"):
        extract(rec, replace(SYNTHETIC_SCHEMA, channels=rec.layout.channels[::-1]))
    bad = rec.data.copy()
    bad[0, 0] = np.nan
    with pytest.raises(FeatureError, match="non-finite"):
        extract(replace(rec, data=bad), SYNTHETIC_SCHEMA)
    with pytest.raises(FeatureError, match="KIMORE"):
        schema_for("KIMORE")
