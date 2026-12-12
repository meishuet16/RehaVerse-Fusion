"""Validation and inclusion-policy tests (synthetic, development-only inputs)."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from datasets import synthetic
from datasets.base import LabelKind, ParseFailure
from datasets.reasons import ExclusionReason as R
from datasets.validation import ValidationSpec, validate_dataset

SPEC = ValidationSpec(
    dataset="SYNTHETIC_DEV",
    exercise_id="dev",
    label_kind=LabelKind.BINARY_CORRECT,
    expected_channels=synthetic.LAYOUT.channels,
    min_frames=10,
    label_mapping={0: "correct", 1: "suboptimal"},
)


def _recs(n=4):
    return synthetic.make_recordings(n_subjects=n, per_subject=2, seed=1)


def test_all_valid_recordings_accepted_and_fingerprint_stable():
    a = validate_dataset(_recs(), SPEC)
    b = validate_dataset(list(reversed(_recs())), SPEC)
    assert len(a.accepted) == 8 and a.exclusions == []
    assert a.fingerprint == b.fingerprint
    assert a.is_synthetic


def _bad(rec):
    nan = rec.data.copy()
    nan[3, 2] = np.nan
    return {
        R.NONFINITE_VALUES: replace(rec, data=nan),
        R.WRONG_SHAPE: replace(rec, data=rec.data[:, 0]),
        R.CHANNEL_MISMATCH: replace(rec, data=rec.data[:, :-1]),
        R.TOO_SHORT: replace(rec, data=rec.data[:5]),
        R.WRONG_EXERCISE: replace(rec, exercise_id="other"),
        R.MISSING_RECORDING: replace(rec, recording_key=" "),
        R.LONG_GAP: replace(rec, timestamps_s=np.arange(rec.n_frames) * 0.251),
        R.MISSING_TIMEBASE: replace(rec, sample_rate_hz=None),
        R.WRONG_DATASET: replace(rec, dataset="other"),
        R.MISSING_SUBJECT: replace(rec, subject_key=""),
        R.INVALID_LABEL: replace(rec, label=2),
        R.TIMESTAMP_LENGTH_MISMATCH: replace(rec, timestamps_s=np.arange(3.0)),
        R.TIMESTAMP_NOT_INCREASING: replace(rec, timestamps_s=np.zeros(rec.n_frames)),
    }


@pytest.mark.parametrize("reason", list(_bad(_recs(1)[0]).keys()))
def test_each_defect_excludes_with_its_reason(reason):
    recs = _recs()
    recs[0] = _bad(recs[0])[reason]
    result = validate_dataset(recs, SPEC)
    assert len(result.accepted) == 7
    assert [e.reason for e in result.exclusions] == [reason]
    assert result.counts_by_reason() == {reason.value: 1}


def test_first_reason_wins_and_others_listed():
    rec = _recs()[0]
    rec = replace(rec, exercise_id="other", label=5)
    result = validate_dataset([rec], SPEC)
    assert result.exclusions[0].reason is R.WRONG_EXERCISE
    assert "INVALID_LABEL" in result.exclusions[0].detail


def test_regression_target_checks():
    spec = replace(SPEC, label_kind=LabelKind.CTS, label_mapping=None, target_range=(0.0, 50.0))
    recs = synthetic.make_recordings(n_subjects=3, per_subject=1, label_kind=LabelKind.CTS)
    recs[0] = replace(recs[0], label=None)
    recs[1] = replace(recs[1], label=float("inf"))
    recs[2] = replace(recs[2], label=80.0)
    reasons = sorted(e.reason for e in validate_dataset(recs, spec).exclusions)
    assert reasons == sorted([R.MISSING_TARGET, R.NONFINITE_TARGET, R.TARGET_OUT_OF_RANGE])


def test_duplicate_keys_and_duplicate_content_exclude_every_copy():
    recs = _recs()
    recs.append(replace(recs[1]))  # same key twice
    recs.append(replace(recs[2], recording_key="alias", subject_key="other-subject"))  # same content
    result = validate_dataset(recs, SPEC)
    counts = result.counts_by_reason()
    assert counts == {"DUPLICATE_CONTENT": 2, "DUPLICATE_RECORDING_KEY": 2}
    assert len(result.accepted) == 8 - 2


def test_parse_failures_count_in_population():
    failure = ParseFailure("x.txt", R.MALFORMED_FILE.value, "ValueError")
    result = validate_dataset(_recs(), SPEC, failures=[failure])
    assert result.n_candidates == 9 and result.counts_by_reason() == {"MALFORMED_FILE": 1}


def test_fingerprint_changes_with_inclusion_label_mapping_or_content():
    recs = _recs()
    base = validate_dataset(recs, SPEC).fingerprint
    assert validate_dataset(recs[:-1], SPEC).fingerprint != base
    assert validate_dataset(recs, replace(SPEC, label_mapping={0: "ok", 1: "suboptimal"})).fingerprint != base
    changed = replace(recs[0], data=recs[0].data + 1.0)
    assert validate_dataset([changed, *recs[1:]], SPEC).fingerprint != base


def test_timebase_and_version_change_fingerprint():
    rec = _recs()[0]
    base = validate_dataset([rec], SPEC).fingerprint
    for changed in (
        replace(rec, sample_rate_hz=25),
        replace(rec, timestamps_s=np.arange(rec.n_frames) / 30),
        replace(rec, dataset_version="other"),
    ):
        assert validate_dataset([changed], SPEC).fingerprint != base
    invalid = replace(rec, layout=replace(rec.layout, joints=rec.layout.joints[::-1]))
    assert validate_dataset([invalid], SPEC).exclusions[0].reason == R.CHANNEL_MISMATCH
