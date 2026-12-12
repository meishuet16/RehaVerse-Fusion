"""Sequence tensors, training-only scalers and deterministic loaders (CNN input).

How the CNN sees a recording, compared with the feature baseline:

* the CNN gets the whole ``prep-v2`` sequence, resampled to 128 steps and
  channel-standardised with statistics from the **inner-training** recordings.
  Resampling removes absolute duration, so the original frame count is kept
  separately (logged, not fed to the model);
* the feature models get ``feat-v2`` vectors, which include ``duration_s``.

Both use the same eligible recordings and the same outer folds.
"""

from __future__ import annotations

import os
import random
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset

from datasets.base import ResearchRecording
from preprocessing.transforms import ChannelScaler, PreprocessConfig, prepare


def seed_everything(seed: int) -> dict:
    """Seed Python, NumPy and PyTorch and request deterministic kernels (CPU)."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    torch.use_deterministic_algorithms(True, warn_only=True)
    return {
        "seed": seed,
        "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
        "torch_threads": torch.get_num_threads(),
    }


def resample_all(
    recordings: Sequence[ResearchRecording], config: PreprocessConfig
) -> tuple[np.ndarray, list[int]]:
    """Return ``(N, 128, C)`` float64 sequences and the original frame counts."""
    prepared = [prepare(r.data, config, r.sample_rate_hz, r.timestamps_s) for r in recordings]
    if not prepared:
        return np.empty((0, config.target_length, config.expected_channels or 0)), []
    return np.stack([p.sequence for p in prepared]), [p.original_frames for p in prepared]


@dataclass
class TargetScaler:
    """Standardises regression targets with training statistics; inverted before evaluation."""

    mean: float = 0.0
    scale: float = 1.0

    @classmethod
    def fit(cls, y: np.ndarray) -> TargetScaler:
        y = np.asarray(y, dtype=np.float64)
        if y.size == 0 or not np.isfinite(y).all():
            raise ValueError("target scaler needs finite training targets")
        sd = float(y.std())
        return cls(float(y.mean()), sd if sd > 1e-12 else 1.0)

    def transform(self, y: np.ndarray) -> np.ndarray:
        return (np.asarray(y, dtype=np.float64) - self.mean) / self.scale

    def inverse(self, z: np.ndarray) -> np.ndarray:
        return np.asarray(z, dtype=np.float64) * self.scale + self.mean


class SequenceTensorDataset(Dataset):
    """``x``: ``(N, T, C)`` scaled sequences -> items ``([C, T] float32, [] float32)``."""

    def __init__(self, x: np.ndarray, y: np.ndarray, length: int, channels: int) -> None:
        if x.ndim != 3 or x.shape[1] != length or x.shape[2] != channels:
            raise ValueError(f"expected (N, {length}, {channels}) sequences, got {x.shape}")
        if len(y) != x.shape[0]:
            raise ValueError("sequences and targets differ in length")
        if not np.isfinite(x).all() or not np.isfinite(np.asarray(y, dtype=np.float64)).all():
            raise ValueError("non-finite sequences or targets")
        self.x = torch.from_numpy(np.ascontiguousarray(x.transpose(0, 2, 1), dtype=np.float32))
        self.y = torch.from_numpy(np.asarray(y, dtype=np.float32))

    def __len__(self) -> int:
        return self.x.shape[0]

    def __getitem__(self, i: int) -> tuple[torch.Tensor, torch.Tensor]:
        return self.x[i], self.y[i]


def make_loader(dataset: SequenceTensorDataset, batch_size: int, shuffle: bool, seed: int) -> DataLoader:
    generator = torch.Generator().manual_seed(seed)
    return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle, generator=generator, num_workers=0)


def scale_sequences(x: np.ndarray, scaler: ChannelScaler) -> np.ndarray:
    return np.stack([scaler.transform(s) for s in x]) if len(x) else x
