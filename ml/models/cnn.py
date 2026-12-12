"""Randomly initialised two-block temporal CNN. One standardised cTS value or binary logit."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import torch
from torch import nn

VERSION = "cnn-v2"
TASKS = ("regression", "binary")


@dataclass(frozen=True)
class CNNConfig:
    in_channels: int
    task: str
    length: int = 128
    widths: tuple[int, ...] = (32, 64)
    kernels: tuple[int, int] = (5, 3)

    def validate(self) -> None:
        if self.task not in TASKS:
            raise ValueError(f"task must be one of {TASKS}")
        if self.in_channels < 1 or not self.widths or any(w < 1 for w in self.widths):
            raise ValueError("channels and widths must be positive")
        if self.widths != (32, 64) or self.kernels != (5, 3) or self.length != 128:
            raise ValueError("invalid cnn-v2 architecture")

    def to_dict(self) -> dict:
        return {**asdict(self), "widths": list(self.widths), "version": VERSION}


class TemporalCNN(nn.Module):
    def __init__(self, config: CNNConfig) -> None:
        super().__init__()
        config.validate()
        self.config = config
        first, second = config.widths
        k1, k2 = config.kernels
        self.features = nn.Sequential(
            nn.Conv1d(config.in_channels, first, k1, padding=k1 // 2),
            nn.ReLU(),
            nn.MaxPool1d(2),
            nn.Conv1d(first, second, k2, padding=k2 // 2),
            nn.ReLU(),
        )
        self.head = nn.Linear(second, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if x.ndim != 3 or x.shape[1] != self.config.in_channels or x.shape[2] != self.config.length:
            raise ValueError(
                f"expected [batch, {self.config.in_channels}, {self.config.length}], got {list(x.shape)}"
            )
        h = self.features(x).mean(dim=2)  # global average pooling over time
        return self.head(h).squeeze(1)


def count_parameters(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


def loss_fn(task: str) -> nn.Module:
    return nn.MSELoss() if task == "regression" else nn.BCEWithLogitsLoss()
