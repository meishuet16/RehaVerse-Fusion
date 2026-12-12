"""Classification metric, class-absence and analysis tests (synthetic values only)."""

from __future__ import annotations

import numpy as np
import pytest
from sklearn.metrics import f1_score

from evaluation.analysis import evaluate
from evaluation.classification import confusion, macro_f1, per_class
from evaluation.predictions import MatchedPredictions

LABELS = (0, 1)


def _matched(y, preds, subjects, folds, regression=False):
    return MatchedPredictions(
        task_id="SYNTHETIC_DEV",
        is_regression=regression,
        is_synthetic=True,
        dataset="SYNTHETIC_DEV",
        dataset_version="dev",
        dataset_fingerprint="f",
        split_id="s",
        split_hash="h",
        keys=[f"r{i}" for i in range(len(y))],
        subjects=np.asarray(subjects),
        folds=np.asarray(folds),
        y_true=np.asarray(y, dtype=float),
        predictions={k: np.asarray(v, dtype=float) for k, v in preds.items()},
    )


def test_confusion_and_macro_f1_match_sklearn():
    y = np.array([0, 0, 1, 1, 1, 0])
    p = np.array([0, 1, 1, 0, 1, 0])
    assert confusion(y, p, LABELS) == [[2, 1], [1, 2]]
    assert macro_f1(y, p, LABELS) == pytest.approx(f1_score(y, p, average="macro", labels=[0, 1]))


def test_majority_predictions_and_absent_class_policy():
    y = np.array([0, 0, 1, 1])
    p = np.zeros(4, dtype=int)  # never predicts class 1
    classes = per_class(y, p, LABELS)
    assert classes[1]["precision"] == 0.0 and classes[1]["f1"] == 0.0 and classes[1]["recall"] == 0.0
    assert macro_f1(y, p, LABELS) == pytest.approx(f1_score(y, p, average="macro", zero_division=0))
    absent = per_class(np.zeros(4, dtype=int), p, LABELS)
    assert absent[1]["recall"] is None and absent[1]["support"] == 0


def _dataset(n_subjects=10, per=4, seed=0):
    rng = np.random.default_rng(seed)
    subjects = np.repeat([f"s{i}" for i in range(n_subjects)], per)
    folds = np.asarray([f"fold{int(s[1:]) % 5}" for s in subjects])
    y = np.tile([0, 1], n_subjects * per // 2)
    good = np.where(rng.random(len(y)) < 0.9, y, 1 - y)
    return y, subjects, folds, {"majority_class": np.zeros_like(y), "cnn1d": good}


def test_classification_report_findings_and_coverage():
    y, subjects, folds, preds = _dataset()
    report = evaluate(_matched(y, preds, subjects, folds), n_boot=300)
    assert report["label_order"] == {"0": "class0", "1": "class1"}
    assert report["coverage"]["true_class_counts"] == {"class0": 20, "class1": 20}
    cnn = report["models"]["cnn1d"]
    assert cnn["macro_f1"]["lower"] <= cnn["macro_f1"]["estimate"] <= cnn["macro_f1"]["upper"]
    assert cnn["confusion_matrix"]["rows_true_cols_pred"] == ["class0", "class1"]
    assert sum(map(sum, cnn["confusion_matrix"]["counts"])) == 40
    assert "better than the reference" in report["findings"][0]
    majority = report["models"]["majority_class"]
    assert majority["recall"]["class1"]["estimate"] == 0.0


def test_cnn_that_does_not_beat_baseline_is_reported_plainly():
    y, subjects, folds, preds = _dataset()
    preds["cnn1d"] = np.zeros_like(y)  # identical to the majority baseline
    report = evaluate(_matched(y, preds, subjects, folds), n_boot=200)
    assert "no clear difference" in report["findings"][0]


def test_per_fold_class_absence_is_explicit():
    y, subjects, folds, preds = _dataset()
    y = y.copy()
    y[folds == "fold0"] = 0
    report = evaluate(_matched(y, preds, subjects, folds), n_boot=200)
    fold = report["models"]["cnn1d"]["per_fold"]["fold0"]
    assert fold["absent_classes"] == ["class1"]
    assert fold["class_metrics"]["class1"]["recall"] is None
    assert fold["class_metrics"]["class1"]["support"] == 0


def test_regression_dispatch_and_worse_model_statement():
    rng = np.random.default_rng(1)
    y = rng.uniform(0, 50, 40)
    subjects = [f"s{i}" for i in range(40)]
    folds = [f"fold{i % 5}" for i in range(40)]
    preds = {"train_fold_mean": np.full(40, y.mean()), "cnn1d": y + 40.0}
    report = evaluate(_matched(y, preds, subjects, folds, regression=True), n_boot=200)
    assert report["primary_estimand"] == "mae_recording_weighted"
    assert "did not improve" in report["findings"][1]
    assert "worse than the reference" in report["findings"][0]
    assert report["error_analysis"]["fold_variability"]["cnn1d"]["n_reported_folds"] == 5


def test_missing_pooled_support_is_json_null():
    import json

    y, subjects, folds, preds = _dataset()
    report = evaluate(_matched(y * 0, preds, subjects, folds), n_boot=100)
    assert report["models"]["cnn1d"]["recall"]["class1"]["estimate"] is None
    json.dumps(report, allow_nan=False)
