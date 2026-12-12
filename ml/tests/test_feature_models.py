"""Feature-model tests: grouped tuning isolation and training-only fitting (synthetic)."""

from __future__ import annotations

import numpy as np
import pytest

from models.feature_models import (
    LOGREG_CS,
    RIDGE_ALPHAS,
    FeatureModelError,
    fit_logreg,
    fit_ridge,
)


def _data(n_subjects=8, per=4, seed=0):
    rng = np.random.default_rng(seed)
    groups = np.repeat([f"g{i}" for i in range(n_subjects)], per)
    x = rng.normal(size=(n_subjects * per, 3))
    y_reg = 2.0 * x[:, 0] + rng.normal(scale=0.1, size=len(x))
    y_cls = (x[:, 1] > 0).astype(int)
    return x, y_reg, y_cls, groups


def test_ridge_grid_is_fixed_and_inner_cv_is_group_disjoint():
    x, y, _, groups = _data()
    _model, record = fit_ridge(x, y, groups)
    assert RIDGE_ALPHAS == (0.1, 1.0, 10.0)
    assert record.tuned and record.inner_folds == 1 and record.chosen in RIDGE_ALPHAS
    for train_groups, val_groups in record.inner_partitions:
        assert not set(train_groups) & set(val_groups)
        assert set(train_groups) | set(val_groups) == set(groups)


def test_final_scaler_is_fitted_on_training_rows_only():
    x, y, _, groups = _data()
    shifted_test = x[:4] + 1000.0  # never passed to fit
    model, _ = fit_ridge(x, y, groups)
    scaler = model.named_steps["standardscaler"]
    np.testing.assert_allclose(scaler.mean_, x.mean(axis=0))
    assert np.isfinite(model.predict(shifted_test)).all()


def test_ridge_tie_and_invalid_inner_membership():
    x, y, ycls, groups = _data(n_subjects=2)
    _, record = fit_ridge(x, np.ones_like(y), groups)
    assert record.chosen == 10
    with pytest.raises(FeatureModelError):
        fit_ridge(x, y, groups, ["unknown"])
    _, record = fit_logreg(x, ycls, groups)
    assert not record.tuned and record.chosen == 1.0


def test_logreg_is_deterministic_and_fixed():
    x, _, y, groups = _data()
    m1, r1 = fit_logreg(x, y, groups, seed=3)
    m2, r2 = fit_logreg(x, y, groups, seed=3)
    assert r1.chosen == r2.chosen and r1.chosen in LOGREG_CS
    np.testing.assert_array_equal(m1.predict(x), m2.predict(x))
    model = m1.named_steps["logisticregression"]
    assert model.class_weight is None and model.max_iter == 1000 and model.alpha == 1 and not r1.tuned


def test_invalid_training_data_raises():
    x, y, ycls, groups = _data()
    with pytest.raises(FeatureModelError):
        fit_ridge(x[:0], y[:0], groups[:0])
    bad = x.copy()
    bad[0, 0] = np.nan
    with pytest.raises(FeatureModelError):
        fit_ridge(bad, y, groups)
    with pytest.raises(FeatureModelError, match="single class"):
        fit_logreg(x, np.zeros_like(ycls), groups)
