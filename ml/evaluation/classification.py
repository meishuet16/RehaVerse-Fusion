"""UI-PRMD binary evaluation (``clsmetrics-v1``). Separate from KIMORE MAE.

Label order is explicit: ``(0, 1)`` = ``("correct", "suboptimal")`` for UI-PRMD.
Confusion-matrix rows are true labels and columns are predictions, in that
order.

Undefined-value policy (matches scikit-learn ``zero_division=0``):

* precision of a never-predicted class = 0.0;
* F1 = 0.0 when precision + recall = 0;
* recall of a class absent from the true labels = ``None`` (undefined, not 0).
  Such a class is listed in ``absent_classes``.

Macro-F1 averages per-class F1 over **both** labels in label order. A bootstrap
replicate missing a true class is skipped (counted in ``n_valid``). The labels
mean "performed correctly" vs "performed in a deliberately suboptimal manner"
by healthy subjects. They support no error-type, severity or clinical
interpretation, and say nothing about webcam users.
"""

from __future__ import annotations

import math

import numpy as np

from evaluation.bootstrap import DEFAULT_N_BOOT, DEFAULT_SEED, METHOD, cluster_draws, interval
from evaluation.predictions import MatchedPredictions
from evaluation.regression import suppressed

VERSION = "clsmetrics-v1"
PRIMARY = "macro_f1"
REFERENCE_MODEL = "majority_class"


def confusion(y: np.ndarray, p: np.ndarray, labels: tuple[int, ...]) -> list[list[int]]:
    return [[int(np.sum((y == t) & (p == q))) for q in labels] for t in labels]


def per_class(y: np.ndarray, p: np.ndarray, labels: tuple[int, ...]) -> dict[int, dict]:
    out = {}
    for c in labels:
        tp = int(np.sum((y == c) & (p == c)))
        support = int(np.sum(y == c))
        predicted = int(np.sum(p == c))
        recall = tp / support if support else None
        precision = tp / predicted if predicted else 0.0
        r = recall or 0.0
        f1 = 2 * precision * r / (precision + r) if precision + r > 0 else 0.0
        out[c] = {"support": support, "precision": precision, "recall": recall, "f1": f1}
    return out


def macro_f1(y: np.ndarray, p: np.ndarray, labels: tuple[int, ...]) -> float:
    return float(np.mean([v["f1"] for v in per_class(y, p, labels).values()]))


def _defined(y: np.ndarray, labels: tuple[int, ...]) -> bool:
    return all(np.any(y == c) for c in labels)


def evaluate_classification(
    matched: MatchedPredictions,
    labels: tuple[int, ...],
    label_names: tuple[str, ...],
    n_boot: int = DEFAULT_N_BOOT,
    seed: int = DEFAULT_SEED,
) -> dict:
    if matched.is_regression:
        raise ValueError("classification evaluation needs a classification prediction set")
    y, subjects, folds = matched.y_true.astype(int), matched.subjects, matched.folds
    draws = cluster_draws(subjects, n_boot, seed)

    def f1_stat(p):
        return lambda idx: macro_f1(y[idx], p[idx], labels) if _defined(y[idx], labels) else math.nan

    def recall_stat(p, c):
        return lambda idx: per_class(y[idx], p[idx], labels)[c]["recall"] if np.any(y[idx] == c) else math.nan

    models = {}
    for name, p_raw in matched.predictions.items():
        p = p_raw.astype(int)
        classes = per_class(y, p, labels)
        per_fold = {}
        for fold in sorted(np.unique(folds)):
            mask = folds == fold
            n_subj, n_rec = len(np.unique(subjects[mask])), int(mask.sum())
            hide = suppressed(n_subj, n_rec)
            per_fold[fold] = {
                "n_subjects": n_subj,
                "n_recordings": n_rec,
                "macro_f1": None if hide else macro_f1(y[mask], p[mask], labels),
                "absent_classes": [label_names[i] for i, c in enumerate(labels) if not np.any(y[mask] == c)],
                "class_metrics": None
                if hide
                else {label_names[i]: v for i, v in enumerate(per_class(y[mask], p[mask], labels).values())},
                "confusion_matrix": None if hide else confusion(y[mask], p[mask], labels),
                "suppressed": hide,
            }
        models[name] = {
            PRIMARY: interval(f1_stat(p), len(y), draws),
            "recall": {
                label_names[i]: {
                    **interval(recall_stat(p, c), len(y), draws),
                    "support": classes[c]["support"],
                }
                for i, c in enumerate(labels)
            },
            "precision": {label_names[i]: classes[c]["precision"] for i, c in enumerate(labels)},
            "confusion_matrix": {
                "rows_true_cols_pred": list(label_names),
                "counts": confusion(y, p, labels),
            },
            "predicted_class_counts": {label_names[i]: int(np.sum(p == c)) for i, c in enumerate(labels)},
            "per_fold": per_fold,
        }
    differences = {}
    if REFERENCE_MODEL in matched.predictions:
        ref = matched.predictions[REFERENCE_MODEL].astype(int)
        for name, p_raw in matched.predictions.items():
            if name == REFERENCE_MODEL:
                continue
            p = p_raw.astype(int)
            differences[f"{name} - {REFERENCE_MODEL}"] = interval(
                lambda idx, p=p: (
                    macro_f1(y[idx], p[idx], labels) - macro_f1(y[idx], ref[idx], labels)
                    if _defined(y[idx], labels)
                    else math.nan
                ),
                len(y),
                draws,
            )
    return {
        "version": VERSION,
        "task_id": matched.task_id,
        "primary_estimand": PRIMARY,
        "label_order": dict(zip(map(str, labels), label_names, strict=True)),
        "zero_division": "precision 0.0 if never predicted; F1 0.0 if P+R=0; recall None if class absent",
        "coverage": {
            "n_recordings": len(y),
            "n_subjects": int(np.unique(subjects).size),
            "n_folds": int(np.unique(folds).size),
            "true_class_counts": {label_names[i]: int(np.sum(y == c)) for i, c in enumerate(labels)},
            "absent_classes": [label_names[i] for i, c in enumerate(labels) if not np.any(y == c)],
        },
        "bootstrap": {"method": METHOD, "n_boot": n_boot, "seed": seed, "paired": True},
        "models": models,
        "paired_macro_f1_differences": differences,
        "interpretation_note": "Positive difference = higher macro-F1 than the majority baseline on the same resampled subjects.",
    }
