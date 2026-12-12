"""Subject-cluster bootstrap over fixed out-of-fold predictions.

Each replicate draws ``n_subjects`` subjects **with replacement** and includes
every recording of each drawn subject, as many times as that subject was
drawn. This keeps within-subject dependence and multiplicity. Frames or
recordings are never resampled independently.

The draws are generated once per evaluation, with a fixed seed, and reused for
every model and every model difference. So comparisons are **paired**: the same
resampled subjects for every model.

What the interval measures: uncertainty in the metric from **which subjects
were sampled**, holding the out-of-fold predictions fixed. It does **not**
include variability from retraining the models, re-drawing folds or the random
seed.

Interval: percentile, two-sided, default 95%, ``n_boot = 2000``, seed
``3103``. Replicates where a statistic is undefined (e.g. a class absent
from the resample) are skipped and counted in ``n_valid``.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np

DEFAULT_N_BOOT = 2000
DEFAULT_SEED = 3103
DEFAULT_LEVEL = 0.95
METHOD = "subject-cluster bootstrap, percentile interval"


class BootstrapError(ValueError):
    pass


def cluster_draws(
    subjects: Sequence[str], n_boot: int = DEFAULT_N_BOOT, seed: int = DEFAULT_SEED
) -> list[np.ndarray]:
    subjects = np.asarray(subjects)
    unique = np.unique(subjects)  # sorted -> deterministic for a given seed
    if unique.size < 2:
        raise BootstrapError("subject-cluster bootstrap needs at least 2 subjects")
    if n_boot < 100:
        raise BootstrapError("use at least 100 replicates")
    members = [np.flatnonzero(subjects == s) for s in unique]
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(n_boot):
        picked = rng.integers(0, unique.size, size=unique.size)
        draws.append(np.concatenate([members[i] for i in picked]))
    return draws


def interval(
    stat: Callable[[np.ndarray], float],
    n: int,
    draws: list[np.ndarray],
    level: float = DEFAULT_LEVEL,
) -> dict:
    """Point estimate on all recordings plus a percentile interval over the shared draws."""
    estimate = float(stat(np.arange(n)))
    if not np.isfinite(estimate):
        estimate = None
    values = np.asarray([stat(idx) for idx in draws], dtype=np.float64)
    valid = values[np.isfinite(values)]
    if valid.size == 0:
        return {"estimate": estimate, "lower": None, "upper": None, "n_valid": 0, "n_boot": len(draws)}
    alpha = (1.0 - level) / 2.0
    lower, upper = np.quantile(valid, [alpha, 1.0 - alpha])
    return {
        "estimate": estimate,
        "lower": float(lower),
        "upper": float(upper),
        "level": level,
        "n_valid": int(valid.size),
        "n_boot": len(draws),
    }
