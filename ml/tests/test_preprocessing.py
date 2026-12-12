"""Sequence transform tests (synthetic arrays only)."""

from __future__ import annotations

import numpy as np
import pytest

from preprocessing.transforms import (
    ChannelScaler,
    PreprocessConfig,
    PreprocessError,
    center_on_joint,
    load_state,
    prepare,
    resample_linear,
    save_state,
)

CFG = PreprocessConfig(target_length=128, min_frames=10, expected_channels=6)


def test_resampling_is_deterministic_and_preserves_endpoints_and_lines():
    t = np.linspace(0, 1, 37)
    data = np.stack([t * 10, -t * 3 + 2, t * 0 + 5, t, t, t], axis=1)
    out = resample_linear(data, 128)
    assert out.shape == (128, 6)
    np.testing.assert_allclose(out[0], data[0])
    np.testing.assert_allclose(out[-1], data[-1])
    np.testing.assert_allclose(out[:, 0], np.linspace(0, 10, 128))  # linear signal stays linear
    np.testing.assert_array_equal(out, resample_linear(data.copy(), 128))


def test_prepare_keeps_original_length_and_duration():
    prepared = prepare(np.ones((60, 6)), CFG, sample_rate_hz=30.0)
    assert prepared.sequence.shape == (128, 6)
    assert prepared.original_frames == 60 and prepared.original_duration_s == 59 / 30
    assert prepare(np.ones((60, 6)), CFG).original_duration_s is None


@pytest.mark.parametrize(
    "bad",
    [np.ones(20), np.ones((5, 6)), np.ones((20, 5)), np.where(np.eye(20, 6) > 0, np.nan, 1.0)],
)
def test_invalid_inputs_are_rejected(bad):
    with pytest.raises(PreprocessError):
        prepare(bad, CFG)


def test_no_recentring_by_default_and_explicit_centring():
    data = np.arange(12, dtype=float).reshape(2, 6)
    assert np.array_equal(prepare(np.repeat(data, 10, axis=0), CFG).sequence[0], data[0])
    centred = center_on_joint(data, joint_index=0, components=3)
    np.testing.assert_allclose(centred[:, :3], 0.0)
    np.testing.assert_allclose(centred[:, 3:], 3.0)


def test_scaler_uses_training_sequences_only():
    rng = np.random.default_rng(0)
    train = [rng.normal(0.0, 1.0, size=(50, 6)) for _ in range(4)]
    shifted_test = rng.normal(100.0, 5.0, size=(50, 6))  # deliberately shifted
    scaler = ChannelScaler().fit(train)
    assert np.all(np.abs(scaler.mean) < 0.5)  # unaffected by the shifted test fixture
    assert scaler.transform(shifted_test).mean() > 50  # test stays visibly shifted
    with pytest.raises(PreprocessError):
        ChannelScaler().fit([])
    with pytest.raises(PreprocessError):
        ChannelScaler().transform(shifted_test)


def test_constant_channel_is_not_divided_by_zero():
    scaler = ChannelScaler().fit([np.ones((10, 6))])
    assert np.isfinite(scaler.transform(np.ones((10, 6)))).all()


def test_state_round_trip(tmp_path):
    scaler = ChannelScaler().fit([np.arange(60.0).reshape(10, 6)])
    save_state(tmp_path / "prep.json", CFG, scaler)
    cfg, loaded = load_state(tmp_path / "prep.json")
    assert cfg == CFG and cfg.version == "prep-v2"
    np.testing.assert_allclose(loaded.mean, scaler.mean)


def test_irregular_time_resampling_and_gap():
    t = np.linspace(0, 1, 20) ** 2
    data = np.tile(t[:, None], (1, 6))
    out = prepare(data, CFG, timestamps_s=t)
    np.testing.assert_allclose(out.sequence[:, 0], np.linspace(0, 1, 128))
    assert out.original_duration_s == 1
    t[-1] += 0.3
    with pytest.raises(PreprocessError, match="gap"):
        prepare(data, CFG, timestamps_s=t)
