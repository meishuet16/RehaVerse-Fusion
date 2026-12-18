"""Synthetic Phase D comparisons and evidence integrity."""

import hashlib

import numpy as np
import pytest

from evaluation.predictions import MatchedPredictions
from scripts.evaluate_m07 import analyse, verify_files


def test_seal_rejects_missing_or_changed_file(tmp_path):
    files = {"example": hashlib.sha256(b"valid").hexdigest()}
    with pytest.raises(ValueError):
        verify_files(tmp_path, files)
    path = tmp_path / "example"
    path.write_bytes(b"valid")
    verify_files(tmp_path, files)
    path.write_bytes(b"changed")
    with pytest.raises(ValueError):
        verify_files(tmp_path, files)


def test_identical_models_use_paired_draws_and_fold_suppression():
    y = np.tile([0, 1], 4)
    pred = np.array([0, 0, 1, 1, 0, 1, 0, 1])
    data = MatchedPredictions(
        task_id="SYNTHETIC_DEV",
        is_regression=False,
        is_synthetic=True,
        dataset="SYNTHETIC_DEV",
        dataset_version="test",
        dataset_fingerprint="test",
        split_id="s",
        split_hash="h",
        keys=list("abcdefgh"),
        subjects=np.repeat(list("abcd"), 2),
        folds=np.repeat(["a", "b"], 4),
        y_true=y,
        predictions={"logreg": pred, "cnn1d": pred, "majority_class": np.zeros_like(y)},
    )
    result = analyse(data, 100, 3103)
    assert result == analyse(data, 100, 3103)
    diff = result["paired_macro_f1_differences"]["cnn1d - logreg"]
    assert diff["estimate"] == diff["lower"] == diff["upper"] == 0
    model = result["models"]["cnn1d"]
    assert model["accuracy"]["estimate"] == 0.75
    assert model["per_fold"]["a"]["accuracy"] is None
    assert result["error_analysis"]["shared_errors"]["both_learned"] == 2
    assert model["accuracy"]["lower"] < model["accuracy"]["upper"]
