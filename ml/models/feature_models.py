"""Leakage-safe feature models (``featmodel-v1``).

* KIMORE: ``StandardScaler -> Ridge``. Alpha comes from a fixed grid
  ``logspace(-2, 2, 5)`` = 0.01, 0.1, 1, 10, 100, chosen by inner MAE.
* UI-PRMD: ``StandardScaler -> LogisticRegression(class_weight="balanced")``.
  C comes from a fixed grid 0.01, 0.1, 1, 10, chosen by inner macro-F1. The
  balanced weights are computed inside ``fit`` from the training labels only.
  scikit-learn 1.10 deprecates ``C``; the equivalent ``alpha = 1/C`` is passed.

Tuning uses ``GroupKFold`` over **subjects** within the outer training fold
only. The scaler is part of the pipeline, so it is refitted inside every inner
training partition and finally on the full outer training fold. If fewer than
``MIN_INNER_GROUPS`` subjects are available, inner CV is not run; the fixed
default (alpha = 1, C = 1) is used and recorded. Inner splits whose training
part lacks a class are skipped and counted. The outer test fold is never seen
here: callers pass training rows only.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import f1_score, mean_absolute_error
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

VERSION = "featmodel-v1"
RIDGE_ALPHAS = tuple(float(a) for a in np.logspace(-2, 2, 5))
LOGREG_CS = (0.01, 0.1, 1.0, 10.0)
DEFAULT_ALPHA = 1.0
DEFAULT_C = 1.0
MIN_INNER_GROUPS = 3
MAX_INNER_FOLDS = 4


class FeatureModelError(ValueError):
    pass


@dataclass
class TuningRecord:
    param: str
    grid: tuple[float, ...]
    chosen: float
    tuned: bool  # False -> fixed default (too few subjects)
    inner_folds: int
    inner_scores: dict[str, float] = field(default_factory=dict)  # local diagnostics only
    skipped_inner_splits: int = 0
    inner_partitions: list[tuple[list[str], list[str]]] = field(default_factory=list, repr=False)


def ridge_pipeline(alpha: float) -> Pipeline:
    return make_pipeline(StandardScaler(), Ridge(alpha=alpha))


def logreg_pipeline(c: float, seed: int = 0) -> Pipeline:
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(alpha=1.0 / c, class_weight="balanced", max_iter=5000, random_state=seed),
    )


def _check(x: np.ndarray, y: np.ndarray, groups: Sequence[str]) -> None:
    if x.ndim != 2 or x.shape[0] == 0 or x.shape[0] != len(y) or len(groups) != len(y):
        raise FeatureModelError("x, y and groups must be non-empty and aligned")
    if not np.isfinite(x).all() or not np.isfinite(np.asarray(y, dtype=np.float64)).all():
        raise FeatureModelError("non-finite training features or targets")


def _tune(x, y, groups, grid, make, score, param, higher_is_better, needs_all_classes=False):
    groups = np.asarray(groups)
    n_groups = len(np.unique(groups))
    if n_groups < MIN_INNER_GROUPS:
        default = DEFAULT_ALPHA if param == "alpha" else DEFAULT_C
        return default, TuningRecord(param, tuple(grid), default, False, 0)
    n_splits = min(MAX_INNER_FOLDS, n_groups)
    record = TuningRecord(param, tuple(grid), grid[0], True, n_splits)
    classes = set(np.unique(y)) if needs_all_classes else None
    splits = list(GroupKFold(n_splits=n_splits).split(x, y, groups))
    for tr, va in splits:
        record.inner_partitions.append((sorted(set(groups[tr])), sorted(set(groups[va]))))
    scores = {}
    for value in grid:
        fold_scores = []
        for tr, va in splits:
            if classes is not None and set(np.unique(y[tr])) != classes:
                record.skipped_inner_splits += 1
                continue
            model = make(value).fit(x[tr], y[tr])
            fold_scores.append(score(y[va], model.predict(x[va])))
        if fold_scores:
            scores[value] = float(np.mean(fold_scores))
    if not scores:
        default = DEFAULT_ALPHA if param == "alpha" else DEFAULT_C
        record.tuned, record.chosen = False, default
        return default, record
    # deterministic: best score, ties -> stronger regularisation (first in grid order for alpha desc / C asc)
    ordered = sorted(
        scores.items(),
        key=lambda kv: (-kv[1] if higher_is_better else kv[1], -kv[0] if param == "alpha" else kv[0]),
    )
    record.chosen = ordered[0][0]
    record.inner_scores = {str(k): v for k, v in scores.items()}
    return record.chosen, record


def fit_ridge(x: np.ndarray, y: np.ndarray, groups: Sequence[str]) -> tuple[Pipeline, TuningRecord]:
    y = np.asarray(y, dtype=np.float64)
    _check(x, y, groups)
    alpha, record = _tune(x, y, groups, RIDGE_ALPHAS, ridge_pipeline, mean_absolute_error, "alpha", False)
    return ridge_pipeline(alpha).fit(x, y), record


def fit_logreg(
    x: np.ndarray, y: np.ndarray, groups: Sequence[str], seed: int = 0
) -> tuple[Pipeline, TuningRecord]:
    y = np.asarray(y, dtype=np.int64)
    _check(x, y, groups)
    if len(np.unique(y)) < 2:
        raise FeatureModelError("training fold contains a single class")

    def macro_f1(a, b):
        return f1_score(a, b, average="macro", zero_division=0)

    c, record = _tune(
        x,
        y,
        groups,
        LOGREG_CS,
        lambda v: logreg_pipeline(v, seed),
        macro_f1,
        "C",
        True,
        needs_all_classes=True,
    )
    return logreg_pipeline(c, seed).fit(x, y), record
