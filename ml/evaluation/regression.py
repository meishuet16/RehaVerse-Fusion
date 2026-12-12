"""KIMORE cTS regression evaluation (``regmetrics-v1``).

Primary estimand, declared before any real result: **recording-weighted
out-of-fold MAE in original cTS units** over every eligible Exercise 1
recording. The protocol expects one Exercise 1 recording per subject, in which
case this equals the subject-weighted MAE. If the data turn out to contain
several recordings per subject, the subject-weighted MAE is reported as a
secondary figure. The same estimand is used for every model.

Also reported: per-fold MAE (an aggregate over that fold's subjects), RMSE,
mean signed error (prediction minus truth), residual quantiles and paired
differences against the training-fold mean. Differences come with an interval
only, never a significance claim.
"""

from __future__ import annotations

import numpy as np

from evaluation.bootstrap import DEFAULT_N_BOOT, DEFAULT_SEED, METHOD, cluster_draws, interval
from evaluation.predictions import MatchedPredictions

VERSION = "regmetrics-v1"
PRIMARY = "mae_recording_weighted"
REFERENCE_MODEL = "train_fold_mean"
MIN_SUBJECTS_PER_CELL = 2
MIN_RECORDINGS_PER_CELL = 5


def mae(y: np.ndarray, p: np.ndarray) -> float:
    return float(np.mean(np.abs(p - y)))


def rmse(y: np.ndarray, p: np.ndarray) -> float:
    return float(np.sqrt(np.mean((p - y) ** 2)))


def subject_weighted_mae(y: np.ndarray, p: np.ndarray, subjects: np.ndarray) -> float:
    errors = np.abs(p - y)
    return float(np.mean([errors[subjects == s].mean() for s in np.unique(subjects)]))


def suppressed(n_subjects: int, n_recordings: int) -> bool:
    return n_subjects < MIN_SUBJECTS_PER_CELL or n_recordings < MIN_RECORDINGS_PER_CELL


def evaluate_regression(
    matched: MatchedPredictions, n_boot: int = DEFAULT_N_BOOT, seed: int = DEFAULT_SEED
) -> dict:
    if not matched.is_regression:
        raise ValueError("regression evaluation needs a regression prediction set")
    y, subjects, folds = matched.y_true, matched.subjects, matched.folds
    draws = cluster_draws(subjects, n_boot, seed)
    multiple = bool(np.any(np.unique(subjects, return_counts=True)[1] > 1))
    models: dict[str, dict] = {}
    for name, p in matched.predictions.items():
        residual = p - y
        per_fold = {}
        for fold in sorted(np.unique(folds)):
            mask = folds == fold
            n_subj, n_rec = len(np.unique(subjects[mask])), int(mask.sum())
            per_fold[fold] = {
                "n_subjects": n_subj,
                "n_recordings": n_rec,
                "mae": None if suppressed(n_subj, n_rec) else mae(y[mask], p[mask]),
                "suppressed": suppressed(n_subj, n_rec),
            }
        models[name] = {
            PRIMARY: interval(lambda idx, p=p: mae(y[idx], p[idx]), len(y), draws),
            "rmse": interval(lambda idx, p=p: rmse(y[idx], p[idx]), len(y), draws),
            "mae_subject_weighted": subject_weighted_mae(y, p, subjects) if multiple else None,
            "mean_signed_error": float(residual.mean()),
            "residual_quantiles": {
                q: float(v)
                for q, v in zip(
                    ("q10", "q25", "median", "q75", "q90"),
                    np.quantile(residual, [0.1, 0.25, 0.5, 0.75, 0.9]),
                    strict=True,
                )
            },
            "per_fold": per_fold,
        }
    differences = {}
    if REFERENCE_MODEL in matched.predictions:
        ref = matched.predictions[REFERENCE_MODEL]
        for name, p in matched.predictions.items():
            if name == REFERENCE_MODEL:
                continue
            differences[f"{name} - {REFERENCE_MODEL}"] = interval(
                lambda idx, p=p: mae(y[idx], p[idx]) - mae(y[idx], ref[idx]), len(y), draws
            )
    return {
        "version": VERSION,
        "task_id": matched.task_id,
        "primary_estimand": PRIMARY,
        "units": "original cTS units",
        "coverage": {
            "n_recordings": len(y),
            "n_subjects": int(np.unique(subjects).size),
            "n_folds": int(np.unique(folds).size),
            "multiple_recordings_per_subject": multiple,
        },
        "bootstrap": {"method": METHOD, "n_boot": n_boot, "seed": seed, "paired": True},
        "models": models,
        "paired_mae_differences": differences,
        "interpretation_note": "Negative difference = lower MAE than the training-fold mean on the same resampled subjects.",
    }
