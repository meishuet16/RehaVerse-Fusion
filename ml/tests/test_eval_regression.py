"""Regression metric and subject-cluster bootstrap tests (synthetic values only)."""

from __future__ import annotations

import numpy as np
import pytest

from evaluation.bootstrap import BootstrapError, cluster_draws, interval
from evaluation.predictions import MatchedPredictions
from evaluation.regression import evaluate_regression, mae, rmse, subject_weighted_mae


def _matched(y, preds: dict, subjects, folds=None):
    n = len(y)
    return MatchedPredictions(
        task_id="SYNTHETIC_DEV",
        is_regression=True,
        is_synthetic=True,
        dataset="SYNTHETIC_DEV",
        dataset_version="dev",
        dataset_fingerprint="f",
        split_id="s",
        split_hash="h",
        keys=[f"r{i}" for i in range(n)],
        subjects=np.asarray(subjects),
        folds=np.asarray(folds or [f"fold{i % 2}" for i in range(n)]),
        y_true=np.asarray(y, dtype=float),
        predictions={k: np.asarray(v, dtype=float) for k, v in preds.items()},
    )


def test_basic_metrics():
    y, p = np.array([1.0, 2.0, 3.0]), np.array([2.0, 2.0, 1.0])
    assert mae(y, p) == 1.0
    assert rmse(y, p) == pytest.approx(np.sqrt(5 / 3))
    # unequal recordings per subject: subject-weighted differs from recording-weighted
    subjects = np.array(["a", "a", "b"])
    assert subject_weighted_mae(y, p, subjects) == pytest.approx((0.5 + 2.0) / 2)


def test_draws_keep_whole_subjects_with_multiplicity():
    subjects = np.array(["a", "a", "a", "b", "c", "c"])  # unequal recordings per subject
    for idx in cluster_draws(subjects, 200, seed=1):
        drawn = subjects[idx]
        counts = {s: int((drawn == s).sum()) for s in "abc"}
        assert counts["a"] % 3 == 0 and counts["c"] % 2 == 0  # never a partial subject
        assert sum(counts[s] // {"a": 3, "b": 1, "c": 2}[s] for s in "abc") == 3  # 3 subjects drawn


def test_draws_are_deterministic_and_need_two_subjects():
    a = cluster_draws(["x", "y", "z"], 150, seed=5)
    b = cluster_draws(["x", "y", "z"], 150, seed=5)
    assert all(np.array_equal(i, j) for i, j in zip(a, b, strict=True))
    with pytest.raises(BootstrapError):
        cluster_draws(["only", "only"], 200)
    with pytest.raises(BootstrapError):
        cluster_draws(["a", "b"], 10)


def test_perfect_predictions_give_zero_interval():
    y = np.arange(10.0)
    report = evaluate_regression(_matched(y, {"cnn1d": y}, [f"s{i}" for i in range(10)]), n_boot=200)
    primary = report["models"]["cnn1d"]["mae_recording_weighted"]
    assert primary["estimate"] == 0.0 and primary["lower"] == 0.0 and primary["upper"] == 0.0


def test_report_with_paired_difference_and_suppression():
    rng = np.random.default_rng(0)
    y = rng.uniform(10, 40, 30)
    subjects = [f"s{i}" for i in range(30)]
    folds = [f"fold{i % 5}" for i in range(30)]
    preds = {"train_fold_mean": np.full(30, y.mean()), "ridge": y + rng.normal(0, 1, 30)}
    report = evaluate_regression(_matched(y, preds, subjects, folds), n_boot=300)
    ridge = report["models"]["ridge"]["mae_recording_weighted"]
    assert ridge["lower"] <= ridge["estimate"] <= ridge["upper"]
    diff = report["paired_mae_differences"]["ridge - train_fold_mean"]
    assert diff["upper"] < 0  # ridge clearly better on this constructed fixture
    assert report["coverage"] == {
        "n_recordings": 30,
        "n_subjects": 30,
        "n_folds": 5,
        "multiple_recordings_per_subject": False,
    }
    assert report["models"]["ridge"]["mae_subject_weighted"] is None
    assert all(not f["suppressed"] for f in report["models"]["ridge"]["per_fold"].values())


def test_small_folds_are_suppressed_and_nan_replicates_counted():
    y = np.arange(4.0)
    report = evaluate_regression(_matched(y, {"cnn1d": y + 1}, ["a", "b", "c", "d"]), n_boot=200)
    assert all(f["suppressed"] and f["mae"] is None for f in report["models"]["cnn1d"]["per_fold"].values())
    result = interval(lambda idx: float("nan"), 4, cluster_draws(["a", "b"], 100))
    assert result["n_valid"] == 0 and result["lower"] is None
