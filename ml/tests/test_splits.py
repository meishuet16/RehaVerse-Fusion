"""Subject-grouped split tests (synthetic keys only)."""

from __future__ import annotations

import copy

import pytest

from common.splits import (
    SplitLeakageError,
    build_split_manifest,
    make_subject_folds,
    split_summary,
    validate_split_manifest,
)

FP = "f" * 64


def _records(n_subjects=10, per_subject=4):
    # linked repetitions: several recordings per subject, both classes per subject
    return [(f"s{s:02d}_r{r}", f"subj{s:02d}", r % 2) for s in range(n_subjects) for r in range(per_subject)]


def _manifest(records, seed=7, n_folds=5):
    return build_split_manifest(
        records, split_id="t_v1", dataset="SYN", dataset_fingerprint=FP, n_folds=n_folds, seed=seed
    )


def _validate(manifest, records, **kw):
    kw.setdefault("required_classes", {0, 1})
    validate_split_manifest(manifest, records, dataset_fingerprint=FP, expected_folds=5, **kw)


def test_folds_are_deterministic_and_seed_dependent():
    keys = [f"k{i}" for i in range(23)]
    assert make_subject_folds(keys, 5, 1) == make_subject_folds(reversed(keys), 5, 1)
    assert make_subject_folds(keys, 5, 1) != make_subject_folds(keys, 5, 2)
    sizes = sorted(len(v) for v in make_subject_folds(keys, 5, 1).values())
    assert sizes == [4, 4, 5, 5, 5]


def test_too_few_subjects_rejected():
    with pytest.raises(ValueError, match="cannot fill"):
        make_subject_folds(["a", "b", "c"], 5, 0)


def test_valid_manifest_covers_everything_exactly_once():
    records = _records()
    manifest = _manifest(records)
    _validate(manifest, records)
    placed = [k for v in manifest["folds"].values() for k in v["test_recordings"]]
    assert sorted(placed) == sorted(k for k, _, _ in records)
    for v in manifest["folds"].values():
        subjects_in_fold = {k.split("_")[0] for k in v["test_recordings"]}
        assert len(subjects_in_fold) == len(v["test_subjects"])  # linked repetitions stay together


def test_rebuild_is_identical():
    records = _records()
    assert _manifest(records) == _manifest(list(reversed(records)))


def test_subject_in_two_folds_is_leakage():
    records = _records()
    manifest = _manifest(records)
    bad = copy.deepcopy(manifest)
    bad["folds"]["fold1"]["test_subjects"].append(bad["folds"]["fold0"]["test_subjects"][0])
    from common.splits import split_hash

    bad["split_hash"] = split_hash(bad)
    with pytest.raises(SplitLeakageError):
        _validate(bad, records)


def test_recording_moved_to_other_fold_is_leakage():
    records = _records()
    bad = copy.deepcopy(_manifest(records))
    moved = bad["folds"]["fold0"]["test_recordings"].pop()
    bad["folds"]["fold1"]["test_recordings"].append(moved)
    with pytest.raises(SplitLeakageError):
        _validate(bad, records)


def test_missing_subject_and_changed_data_are_rejected():
    records = _records()
    manifest = _manifest(records)
    with pytest.raises(ValueError, match="coverage"):
        _validate(manifest, [*records, ("new_r0", "subj99", 0)])
    with pytest.raises(ValueError, match="fingerprint"):
        validate_split_manifest(manifest, records, dataset_fingerprint="0" * 64, expected_folds=5)


def test_edited_manifest_and_duplicate_records_are_rejected():
    records = _records()
    edited = copy.deepcopy(_manifest(records))
    edited["seed"] = 8
    with pytest.raises(ValueError, match="split_hash"):
        _validate(edited, records)
    with pytest.raises(SplitLeakageError, match="twice"):
        _validate(_manifest(records), [*records, records[0]])


def test_missing_class_in_fold_detected():
    records = [(f"s{s}_r{r}", f"subj{s}", 0 if s < 9 else r % 2) for s in range(10) for r in range(2)]
    with pytest.raises(ValueError, match="class"):
        _validate(_manifest(records), records)


def test_summary_is_aggregate_only():
    records = _records()
    summary = split_summary(_manifest(records), records)
    text = str(summary)
    assert "subj0" not in text and "s00_r" not in text
    assert sum(f["test_recordings"] for f in summary["folds"].values()) == len(records)
    assert all(f["test_class_counts"] == {"0": 4, "1": 4} for f in summary["folds"].values())


def test_rehash_cannot_hide_reassigned_subjects_or_inner_leakage():
    from common.splits import split_hash

    records = _records()
    manifest = _manifest(records, seed=3103)
    for fold in manifest["folds"].values():
        assert len(fold["validation_subjects"]) == 2
        assert not set(fold["validation_subjects"]) & set(fold["test_subjects"])
    bad = copy.deepcopy(manifest)
    bad["folds"]["fold0"]["validation_subjects"] = bad["folds"]["fold0"]["test_subjects"]
    bad["split_hash"] = split_hash(bad)
    with pytest.raises(SplitLeakageError):
        _validate(bad, records)
    folds = manifest["folds"]
    folds["fold0"], folds["fold1"] = folds["fold1"], folds["fold0"]
    manifest["split_hash"] = split_hash(manifest)
    with pytest.raises(SplitLeakageError):
        _validate(manifest, records)
