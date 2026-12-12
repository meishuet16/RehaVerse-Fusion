"""Compact temporal 1D CNN trained from scratch (``cnn-v1``).

Input: ``float32`` tensor ``[batch, channels, 128]``, channels-first. These
are the ``prep-v1`` resampled sequences after the training-fitted channel
scaler.

Architecture, with ``widths = (16, 32, 64)`` and ``kernel = 5``:

    3 x [Conv1d(k=5, padding=2) -> ReLU -> MaxPool1d(2) -> Dropout(p)]   128 -> 64 -> 32 -> 16 steps
    global average pooling over time                                     [batch, 64]
    Linear(64, 1)                                                        [batch, 1] -> squeeze -> [batch]

Output convention: always one value per recording, shape ``[batch]``.

* regression (KIMORE cTS): the value is a cTS prediction in **training-fold
  standardised units**. The trainer inverts the training-fitted target scaler,
  so evaluation is in original cTS units. No output clipping is applied because
  no verified label range exists yet.
* binary (UI-PRMD): the value is a single **logit** for class 1 (suboptimal),
  trained with ``BCEWithLogitsLoss``. Predicted class = ``logit > 0``.

Loss choice: regression uses ``HuberLoss(delta=1.0)`` on standardised targets.
It is robust to a few extreme scores in a small sample, and evaluation still
reports MAE.

Size: about 18.3k parameters for the 66 UI-PRMD Kinect channels (see
``count_parameters``). The model is kept small because the datasets have tens of
subjects, not thousands. No batch normalisation, because small and uneven
batches make its statistics unstable. Weights use PyTorch's default random
initialisation under a fixed seed; no pretrained weights are ever loaded.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import torch
from torch import nn

VERSION = "cnn-v1"
TASKS = ("regression", "binary")


@dataclass(frozen=True)
class CNNConfig:
    in_channels: int
    task: str
    length: int = 128
    widths: tuple[int, ...] = (16, 32, 64)
    kernel_size: int = 5
    dropout: float = 0.1

    def validate(self) -> None:
        if self.task not in TASKS:
            raise ValueError(f"task must be one of {TASKS}")
        if self.in_channels < 1 or not self.widths or any(w < 1 for w in self.widths):
            raise ValueError("channels and widths must be positive")
        if not 2 <= len(self.widths) <= 3:
            raise ValueError("cnn-v1 uses two or three convolutional blocks")
        if self.kernel_size % 2 != 1:
            raise ValueError("kernel_size must be odd so padding keeps the length")
        if self.length % (2 ** len(self.widths)) != 0:
            raise ValueError("length must be divisible by the total pooling factor")
        if not 0.0 <= self.dropout < 1.0:
            raise ValueError("dropout must be in [0, 1)")

    def to_dict(self) -> dict:
        return {**asdict(self), "widths": list(self.widths), "version": VERSION}


class TemporalCNN(nn.Module):
    def __init__(self, config: CNNConfig) -> None:
        super().__init__()
        config.validate()
        self.config = config
        blocks: list[nn.Module] = []
        in_ch = config.in_channels
        for width in config.widths:
            blocks += [
                nn.Conv1d(in_ch, width, config.kernel_size, padding=config.kernel_size // 2),
                nn.ReLU(),
                nn.MaxPool1d(2),
                nn.Dropout(config.dropout),
            ]
            in_ch = width
        self.features = nn.Sequential(*blocks)
        self.head = nn.Linear(in_ch, 1)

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
    return nn.HuberLoss(delta=1.0) if task == "regression" else nn.BCEWithLogitsLoss()
