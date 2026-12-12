"""Training-fold statistical baselines (``baseline-v1``).

* ``TrainMeanRegressor``: predicts the mean of the training targets (KIMORE cTS).
* ``MajorityClassifier``: predicts the most frequent training class (UI-PRMD).
  Ties go to the smallest label value, deterministically.

Both see training labels only and ignore the inputs at prediction time beyond
their count. Empty or invalid training data raise ``BaselineError``.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence

import numpy as np

VERSION = "baseline-v1"


class BaselineError(ValueError):
    """Raised for empty or invalid training data, or use before fitting."""


class TrainMeanRegressor:
    name = "train_fold_mean"

    def __init__(self) -> None:
        self.mean_: float | None = None

    def fit(self, y_train: Sequence[float]) -> TrainMeanRegressor:
        y = np.asarray(y_train, dtype=np.float64)
        if y.ndim != 1 or y.size == 0:
            raise BaselineError("need a non-empty 1-D array of training targets")
        if not np.isfinite(y).all():
            raise BaselineError("training targets must be finite")
        self.mean_ = float(y.mean())
        return self

    def predict(self, n: int) -> np.ndarray:
        if self.mean_ is None:
            raise BaselineError("not fitted")
        return np.full(n, self.mean_, dtype=np.float64)


class MajorityClassifier:
    name = "majority_class"

    def __init__(self) -> None:
        self.label_: int | None = None
        self.counts_: dict[int, int] = {}

    def fit(self, y_train: Sequence[int]) -> MajorityClassifier:
        if len(y_train) == 0:
            raise BaselineError("need at least one training label")
        labels = []
        for value in y_train:
            if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
                if isinstance(value, float) and math.isfinite(value) and value.is_integer():
                    value = int(value)
                else:
                    raise BaselineError("training labels must be integers")
            labels.append(int(value))
        self.counts_ = dict(sorted(Counter(labels).items()))
        top = max(self.counts_.values())
        self.label_ = min(k for k, c in self.counts_.items() if c == top)
        return self

    def predict(self, n: int) -> np.ndarray:
        if self.label_ is None:
            raise BaselineError("not fitted")
        return np.full(n, self.label_, dtype=np.int64)
