"""Prediction-set matching tests on synthetic fixture directories (development only)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from evaluation.predictions import ComparabilityError, load_prediction_set, match_prediction_sets

CONFIG = {
    "task_id": "SYNTHETIC_DEV",
    "dataset": "SYNTHETIC_DEV",
    "dataset_version": "dev",
    "dataset_fingerprint": "f" * 64,
    "split_id": "syn_v1",
    "split_hash": "h" * 64,
    "is_synthetic": True,
}


def _rows(model, preds, folds=None, subjects=None, truths=None):
    n = len(preds)
    subjects = subjects or [f"subj{i // 2}" for i in range(n)]
    folds = folds or [f"fold{(i // 2) % 2}" for i in range(n)]
    truths = truths or [i % 2 for i in range(n)]
    return [
        {
            "recording_key": f"r{i}",
            "subject_key": subjects[i],
            "fold": folds[i],
            "model": model,
            "y_true": truths[i],
            "y_pred": preds[i],
        }
        for i in range(n)
    ]


def write_set(root: Path, run: str, model: str, rows, status="COMPLETED", config=None) -> Path:
    run_dir = root / run
    model_dir = run_dir / model
    model_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "run_config.json").write_text(json.dumps(config or CONFIG))
    manifest = {
        "is_synthetic": (config or CONFIG)["is_synthetic"],
        "model": model,
        "run_id": f"{run}/{model}",
        "status": status,
        "task_id": "SYNTHETIC_DEV",
    }
    (model_dir / "manifest.json").write_text(json.dumps(manifest))
    if rows is not None:
        with (model_dir / "predictions.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    return model_dir


def _pair(tmp_path, rows_b=None, config_b=None, status_b="COMPLETED"):
    a = write_set(tmp_path, "runA", "majority_class", _rows("majority_class", [0] * 8))
    b = write_set(tmp_path, "runB", "cnn1d", rows_b or _rows("cnn1d", [1, 0] * 4), status_b, config_b)
    return load_prediction_set(a), b


def test_matched_sets_align_by_recording(tmp_path):
    a, b = _pair(tmp_path)
    rows = _rows("cnn1d", [1, 0] * 4)[::-1]  # different row order is fine
    b = write_set(tmp_path, "runC", "cnn1d", rows)
    matched = match_prediction_sets([a, load_prediction_set(b)], labels=(0, 1))
    assert matched.models == ["majority_class", "cnn1d"]
    assert matched.keys == sorted(f"r{i}" for i in range(8))
    assert matched.predictions["cnn1d"][matched.keys.index("r0")] == 1


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"split_hash": "x" * 64}, "split_hash"),
        ({"dataset_fingerprint": "0" * 64}, "dataset_fingerprint"),
        ({"is_synthetic": False}, "is_synthetic"),
    ],
)
def test_mismatched_split_or_population_rejected(tmp_path, change, message):
    a, b = _pair(tmp_path, config_b={**CONFIG, **change})
    with pytest.raises(ComparabilityError, match=message):
        match_prediction_sets([a, load_prediction_set(b)])


def test_missing_recording_fold_or_subject_change_rejected(tmp_path):
    a, _ = _pair(tmp_path)
    fewer = write_set(tmp_path, "r1", "cnn1d", _rows("cnn1d", [0] * 6))
    with pytest.raises(ComparabilityError, match="held-out recordings differ"):
        match_prediction_sets([a, load_prediction_set(fewer)])
    moved = _rows("cnn1d", [0] * 8)
    moved[0]["fold"] = moved[1]["fold"] = "fold9"
    with pytest.raises(ComparabilityError, match="fold assignment"):
        match_prediction_sets([a, load_prediction_set(write_set(tmp_path, "r2", "cnn1d", moved))])


def test_duplicate_nonfinite_and_malformed_files_fail_closed(tmp_path):
    dup = _rows("cnn1d", [0] * 8)
    dup[1]["recording_key"] = "r0"
    with pytest.raises(ComparabilityError, match="duplicate"):
        load_prediction_set(write_set(tmp_path, "d", "cnn1d", dup))
    nan = _rows("cnn1d", [0] * 8)
    nan[0]["y_pred"] = "nan"
    with pytest.raises(ComparabilityError, match="non-finite"):
        load_prediction_set(write_set(tmp_path, "n", "cnn1d", nan))
    bad = write_set(tmp_path, "m", "cnn1d", _rows("cnn1d", [0] * 8))
    (bad / "manifest.json").write_text("{not json")
    with pytest.raises(ComparabilityError, match="malformed"):
        load_prediction_set(bad)
    with pytest.raises(ComparabilityError, match="missing predictions"):
        load_prediction_set(write_set(tmp_path, "f", "cnn1d", None, status="FAILED"))


def test_incomplete_run_and_leaky_folds_rejected(tmp_path):
    a, b = _pair(tmp_path, status_b="RUNNING")
    with pytest.raises(ComparabilityError, match="not COMPLETED"):
        match_prediction_sets([a, load_prediction_set(b)])
    leaky = _rows("majority_class", [0] * 8, folds=["fold0", "fold1"] * 4)
    a2 = load_prediction_set(write_set(tmp_path, "L", "majority_class", leaky))
    with pytest.raises(ComparabilityError, match="leakage"):
        match_prediction_sets([a2])


def test_label_set_and_duplicate_models_enforced(tmp_path):
    a, _ = _pair(tmp_path)
    odd = load_prediction_set(write_set(tmp_path, "o", "cnn1d", _rows("cnn1d", [2] * 8)))
    with pytest.raises(ComparabilityError, match="label set"):
        match_prediction_sets([a, odd], labels=(0, 1))
    with pytest.raises(ComparabilityError, match="only once"):
        match_prediction_sets([a, a])


def test_fractional_classes_are_not_truncated(tmp_path):
    a, b = _pair(tmp_path, rows_b=_rows("cnn1d", [0.25] * 8))
    with pytest.raises(ComparabilityError, match="label set"):
        match_prediction_sets([a, load_prediction_set(b)], labels=(0, 1))
