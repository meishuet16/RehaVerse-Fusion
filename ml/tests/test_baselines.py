"""Baseline tests: training labels only, deterministic ties, explicit failures."""

from __future__ import annotations

import math

import numpy as np
import pytest

from models.baselines import BaselineError, MajorityClassifier, TrainMeanRegressor


def test_train_mean_uses_only_training_targets():
    model = TrainMeanRegressor().fit([10.0, 20.0, 30.0])
    preds = model.predict(4)
    assert preds.shape == (4,) and np.all(preds == 20.0)
    # outer test targets are never passed to the model: a shifted test set does not change it
    assert TrainMeanRegressor().fit([10.0, 20.0, 30.0]).predict(1)[0] == 20.0


@pytest.mark.parametrize("bad", [[], [1.0, math.nan], [[1.0, 2.0]]])
def test_train_mean_rejects_invalid_training(bad):
    with pytest.raises(BaselineError):
        TrainMeanRegressor().fit(bad)


def test_majority_and_deterministic_tie():
    assert MajorityClassifier().fit([1, 1, 0]).predict(3).tolist() == [1, 1, 1]
    assert MajorityClassifier().fit([1, 0, 1, 0]).label_ == 0  # tie -> smallest label
    assert MajorityClassifier().fit([1.0, 1.0, 0.0]).label_ == 1
    assert MajorityClassifier().fit(np.array([0, 1, 1])).predict(2).dtype == np.int64


@pytest.mark.parametrize("bad", [[], [0.5, 1.0], [True, False], ["a"]])
def test_majority_rejects_invalid_training(bad):
    with pytest.raises(BaselineError):
        MajorityClassifier().fit(bad)


def test_unfitted_models_raise():
    with pytest.raises(BaselineError):
        TrainMeanRegressor().predict(1)
    with pytest.raises(BaselineError):
        MajorityClassifier().predict(1)
