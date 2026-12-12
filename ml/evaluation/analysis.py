"""Task dispatch and aggregate error analysis (non-identifying).

``evaluate`` picks the task's metric set (KIMORE regression or UI-PRMD
classification; the two are never mixed) and adds ``findings``: factual
statements generated from the numbers. For each model compared with the
reference baseline, the statement says whether the paired bootstrap interval
of the difference lies entirely on the better side, entirely on the worse side,
or includes zero. A CNN that does not beat the baseline is reported as such.
These are observations, not causal explanations or significance tests.
"""

from __future__ import annotations

import numpy as np

from evaluation.bootstrap import DEFAULT_N_BOOT, DEFAULT_SEED
from evaluation.classification import confusion, evaluate_classification, macro_f1, per_class
from evaluation.predictions import MatchedPredictions
from evaluation.regression import evaluate_regression

LABELS = {
    "UIPRMD_M07_BINARY": ((0, 1), ("correct", "suboptimal")),
    "SYNTHETIC_DEV": ((0, 1), ("class0", "class1")),
}


def _direction(diff: dict, lower_is_better: bool) -> str:
    lo, hi = diff.get("lower"), diff.get("upper")
    if lo is None or hi is None:
        return "interval undefined"
    better = hi < 0 if lower_is_better else lo > 0
    worse = lo > 0 if lower_is_better else hi < 0
    if better:
        return "better than the reference: the paired interval excludes zero"
    if worse:
        return "worse than the reference: the paired interval excludes zero"
    return "no clear difference from the reference: the paired interval includes zero"


def _fold_spread(per_fold: dict, key: str) -> dict:
    values = [f[key] for f in per_fold.values() if f[key] is not None]
    if not values:
        return {"min": None, "max": None, "n_reported_folds": 0}
    return {"min": float(np.min(values)), "max": float(np.max(values)), "n_reported_folds": len(values)}


def evaluate(matched: MatchedPredictions, n_boot: int = DEFAULT_N_BOOT, seed: int = DEFAULT_SEED) -> dict:
    if matched.is_regression:
        report = evaluate_regression(matched, n_boot, seed)
        metric, diffs, lower_better = "mae_recording_weighted", "paired_mae_differences", True
        fold_key, reference = "mae", "train_fold_mean"
    else:
        labels, names = LABELS[matched.task_id]
        report = evaluate_classification(matched, labels, names, n_boot, seed)
        metric, diffs, lower_better = "macro_f1", "paired_macro_f1_differences", False
        fold_key, reference = "macro_f1", "majority_class"

    findings = []
    for name, diff in report[diffs].items():
        model = name.split(" - ")[0]
        est = diff["estimate"]
        findings.append(
            f"{model} vs {reference}: difference in {metric} = {est:.3f} "
            f"(95% subject-cluster interval {diff['lower']:.3f} to {diff['upper']:.3f}); "
            f"{_direction(diff, lower_better)}."
            if diff.get("lower") is not None
            else f"{model} vs {reference}: interval undefined."
        )
        if est is not None and (est >= 0 if lower_better else est <= 0):
            findings.append(f"{model} did not improve on {reference} by pooled {metric}.")
    if reference not in report["models"]:
        findings.append(
            f"Reference baseline {reference} not in this comparison; no paired differences reported."
        )
    report["coverage"]["prediction_failures"] = 0  # incomplete sets rejected before evaluation
    report["coverage"]["eligible_coverage"] = 1.0
    report["error_analysis"] = {
        "fold_variability": {m: _fold_spread(v["per_fold"], fold_key) for m, v in report["models"].items()},
        "suppression_rule": "per-fold cells with fewer than 2 subjects or 5 recordings are not reported",
    }
    report["findings"] = findings
    report["is_synthetic"] = matched.is_synthetic
    report["dataset"] = matched.dataset
    report["dataset_version"] = matched.dataset_version
    report["dataset_fingerprint"] = matched.dataset_fingerprint
    report["split_id"] = matched.split_id
    report["split_hash"] = matched.split_hash
    return report


def restricted_diagnostics(matched: MatchedPredictions) -> dict:
    """Local only. Never consumed by the public bundle builder."""
    output = {}
    y = matched.y_true
    for model, p in matched.predictions.items():

        def summary(mask, p=p):
            if matched.is_regression:
                return {"mae": float(np.mean(np.abs(p[mask] - y[mask])))}
            labels = LABELS[matched.task_id][0]
            return {
                "macro_f1": macro_f1(y[mask], p[mask], labels),
                "classes": per_class(y[mask], p[mask], labels),
                "confusion": confusion(y[mask], p[mask], labels),
            }

        detail = {
            "per_subject": {s: summary(matched.subjects == s) for s in np.unique(matched.subjects)},
            "per_fold": {k: summary(matched.folds == k) for k in np.unique(matched.folds)},
        }
        if matched.is_regression:
            detail["largest_errors"] = [
                {"recording_key": matched.keys[i], "residual": float(p[i] - y[i])}
                for i in np.argsort(-np.abs(p - y), kind="stable")[:5]
            ]
            detail["label_quartiles"] = np.quantile(y, [0.25, 0.5, 0.75]).tolist()
        output[model] = detail
    return output
