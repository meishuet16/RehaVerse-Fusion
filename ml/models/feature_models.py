"""Standardise inside the saved inner split for Ridge, then refit on outer training."""

from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

from common.splits import validation_subjects

VERSION = "featmodel-v2"
RIDGE_ALPHAS = (0.1, 1.0, 10.0)
LOGREG_CS = (1.0,)


class FeatureModelError(ValueError):
    pass


@dataclass
class TuningRecord:
    param: str
    grid: tuple[float, ...]
    chosen: float
    tuned: bool  # False -> fixed default (prespecified)
    inner_folds: int
    inner_scores: dict[str, float] = field(default_factory=dict)  # local diagnostics only
    scaler: dict = field(default_factory=dict)
    inner_partitions: list[tuple[list[str], list[str]]] = field(default_factory=list, repr=False)


def ridge_pipeline(alpha: float) -> Pipeline:
    return make_pipeline(StandardScaler(), Ridge(alpha=alpha))


def logreg_pipeline(c: float, seed: int = 3103) -> Pipeline:
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(alpha=1.0 / c, max_iter=1000, random_state=seed),
    )


def _check(x: np.ndarray, y: np.ndarray, groups: Sequence[str]) -> None:
    if x.ndim != 2 or x.shape[0] == 0 or x.shape[0] != len(y) or len(groups) != len(y):
        raise FeatureModelError("x, y and groups must be non-empty and aligned")
    if not np.isfinite(x).all() or not np.isfinite(np.asarray(y, dtype=np.float64)).all():
        raise FeatureModelError("non-finite training features or targets")


def _refit(model, x, y, record):
    model.fit(x, y)
    scale = model.named_steps["standardscaler"]
    record.scaler = {"mean": scale.mean_.tolist(), "scale": scale.scale_.tolist()}
    return model, record


def fit_ridge(
    x: np.ndarray, y: np.ndarray, groups: Sequence[str], validation: Sequence[str] | None = None
) -> tuple[Pipeline, TuningRecord]:
    y = np.asarray(y, dtype=float)
    _check(x, y, groups)
    held = set(validation_subjects(groups, 3103) if validation is None else validation)
    if not held or not held < set(groups):
        raise FeatureModelError("invalid inner validation subjects")
    mask = np.isin(groups, list(held))
    scores = {}
    for alpha in RIDGE_ALPHAS:
        fitted = ridge_pipeline(alpha).fit(x[~mask], y[~mask])
        scores[alpha] = float(mean_absolute_error(y[mask], fitted.predict(x[mask])))
    best = min(scores, key=lambda a: (scores[a], -a))
    record = TuningRecord("alpha", RIDGE_ALPHAS, best, True, 1, {str(k): v for k, v in scores.items()})
    record.inner_partitions.append((sorted(set(groups) - held), sorted(held)))
    return _refit(ridge_pipeline(best), x, y, record)


def fit_logreg(
    x: np.ndarray, y: np.ndarray, groups: Sequence[str], seed: int = 3103
) -> tuple[Pipeline, TuningRecord]:
    y = np.asarray(y)
    _check(x, y, groups)
    if set(np.unique(y)) != {0, 1}:
        raise FeatureModelError("training fold contains a single class or invalid labels")
    return _refit(logreg_pipeline(1.0, seed), x, y, TuningRecord("C", LOGREG_CS, 1.0, False, 0))
