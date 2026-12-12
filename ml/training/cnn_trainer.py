"""Per-fold CNN training with subject-level inner validation and early stopping.

For one outer fold, the caller passes **outer-training** recordings and the
outer-test sequences. Inside:

1. Validation subjects: ``round(validation_fraction * n_train_subjects)``
   subjects (at least 1), drawn with a seeded shuffle from the outer-training
   subjects only. Fewer than 2 training subjects means inner validation is
   infeasible: the fold fails with ``InnerValidationInfeasible`` and the test
   fold is never used instead. For binary tasks, the validation and inner-train
   sets must both contain each class, otherwise the fold fails explicitly.
2. The channel scaler (and, for regression, the target scaler) is fitted on
   inner-training recordings only.
3. Adam with explicit non-bias L2, at most ``max_epochs`` epochs. Stops when the
   selection metric has not improved for ``patience`` epochs. A non-finite
   training or validation loss aborts the fold.
4. The best-epoch weights are restored and the outer-test sequences are
   predicted **once**. Regression predictions are inverted to original units.
"""

from __future__ import annotations

import copy
import math
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import torch

from common.splits import validation_subjects
from models.cnn import CNNConfig, TemporalCNN, count_parameters, loss_fn
from preprocessing.transforms import ChannelScaler
from training.sequence_data import (
    SequenceTensorDataset,
    TargetScaler,
    make_loader,
    scale_sequences,
    seed_everything,
)

TRAINER_VERSION = "cnn-trainer-v2"


class InnerValidationInfeasible(RuntimeError):
    pass


class NonFiniteLoss(RuntimeError):
    pass


@dataclass(frozen=True)
class TrainConfig:
    widths: tuple[int, ...] = (32, 64)
    kernels: tuple[int, int] = (5, 3)
    target_length: int = 128
    lr: float = 1e-3
    weight_decay: float = 0
    l2: float = 1e-4
    min_delta: float = 1e-4
    batch_size: int = 16
    max_epochs: int = 100
    patience: int = 10
    validation_fraction: float = 0.2
    seed: int = 3103
    device: str = "cpu"
    version: str = "cnn-v2"

    @classmethod
    def from_json(cls, raw: dict) -> TrainConfig:
        arch, opt = raw["architecture"], raw["optimizer"]
        if opt.get("name") != "Adam":
            raise ValueError("cnn-v2 uses Adam")
        cfg = cls(
            widths=tuple(arch["widths"]),
            kernels=tuple(arch["kernels"]),
            l2=float(raw["l2"]),
            min_delta=float(raw["min_delta"]),
            target_length=int(raw["target_length"]),
            lr=float(opt["lr"]),
            weight_decay=float(opt["weight_decay"]),
            batch_size=int(raw["batch_size"]),
            max_epochs=int(raw["max_epochs"]),
            patience=int(raw["patience"]),
            validation_fraction=float(raw["validation_fraction"]),
            seed=int(raw["seed"]),
            device=str(raw["device"]),
            version=str(raw["version"]),
        )
        cfg.validate()
        return cfg

    def validate(self) -> None:
        if not (
            0 < self.lr < 1
            and self.weight_decay == 0
            and self.l2 == 1e-4
            and self.min_delta == 1e-4
            and self.version == "cnn-v2"
        ):
            raise ValueError("invalid cnn-v2 regularisation, delta, version or learning rate")
        if not (1 <= self.max_epochs <= 100):
            raise ValueError("max_epochs must be between 1 and 100 (bounded execution)")
        if not (1 <= self.patience <= self.max_epochs) or self.batch_size < 1:
            raise ValueError("invalid patience or batch_size")
        if not 0 < self.validation_fraction < 0.5:
            raise ValueError("validation_fraction must be in (0, 0.5)")
        if self.device != "cpu" and not self.device.startswith("cuda"):
            raise ValueError("device must be 'cpu' or 'cuda[:n]'")


@dataclass
class FoldOutput:
    test_predictions: np.ndarray  # original units (regression) or logits (binary)
    best_epoch: int
    epochs_run: int
    best_val_metric: float
    history: list[dict]
    n_parameters: int
    n_inner_train_subjects: int
    n_val_subjects: int
    runtime_s: float
    stopped_early: bool
    fitted_state: dict = field(default_factory=dict)  # channel + target scaler (inner-train only)
    val_subject_keys: list[str] = field(repr=False, default_factory=list)  # local diagnostics only
    state_dict: dict = field(repr=False, default_factory=dict)


def choose_validation_subjects(subjects: list[str], fraction: float, seed: int) -> list[str]:
    unique = sorted(set(subjects))
    if len(unique) < 2:
        raise InnerValidationInfeasible(
            f"{len(unique)} training subject(s); cannot hold out validation subjects"
        )
    return validation_subjects(unique, seed, fraction)


def weight_penalty(model: torch.nn.Module) -> torch.Tensor:
    return sum(
        p.square().sum()
        for name, p in model.named_parameters()
        if p.requires_grad and not name.endswith("bias")
    )


def _evaluate(model, loader, task, target_scaler, device) -> tuple[float, float]:
    """Return (loss on model scale, selection metric). Metric: MAE in original units or BCE."""
    model.eval()
    crit = loss_fn(task)
    losses, abs_err, n = [], 0.0, 0
    with torch.no_grad():
        for xb, yb in loader:
            out = model(xb.to(device))
            losses.append(crit(out, yb.to(device)).item() * len(yb))
            if task == "regression":
                pred = target_scaler.inverse(out.cpu().numpy())
                abs_err += float(np.abs(pred - target_scaler.inverse(yb.numpy())).sum())
            n += len(yb)
    loss = sum(losses) / n
    return loss, (abs_err / n if task == "regression" else loss)


def train_fold(
    x_train: np.ndarray,
    y_train: np.ndarray,
    groups_train: np.ndarray,
    x_test: np.ndarray,
    task: str,
    config: TrainConfig,
    fold_seed: int,
    checkpoint_path: Path | None = None,
    held_out: list[str] | None = None,
) -> FoldOutput:
    """``x_*``: resampled, unscaled ``(N, T, C)`` sequences from ``training.sequence_data.resample_all``."""
    config.validate()
    started = time.perf_counter()
    seed_everything(fold_seed)
    device = torch.device(config.device)
    val_subjects = (
        held_out
        if held_out is not None
        else choose_validation_subjects(list(groups_train), config.validation_fraction, fold_seed)
    )
    if not set(val_subjects) or not set(val_subjects) < set(groups_train):
        raise InnerValidationInfeasible("invalid validation subjects")
    val_mask = np.isin(groups_train, val_subjects)
    tr_mask = ~val_mask
    if task == "binary":
        classes = {0, 1}
        if (
            set(np.unique(y_train[tr_mask]).astype(int)) != classes
            or set(np.unique(y_train[val_mask]).astype(int)) != classes
        ):
            raise InnerValidationInfeasible("inner train or validation subjects lack a class")

    scaler = ChannelScaler().fit(list(x_train[tr_mask]))
    target_scaler = TargetScaler.fit(y_train[tr_mask]) if task == "regression" else TargetScaler()
    channels = x_train.shape[2]

    def dataset(x, y):
        y_model = target_scaler.transform(y) if task == "regression" else y
        return SequenceTensorDataset(scale_sequences(x, scaler), y_model, config.target_length, channels)

    train_loader = make_loader(
        dataset(x_train[tr_mask], y_train[tr_mask]), config.batch_size, True, fold_seed
    )
    val_loader = make_loader(
        dataset(x_train[val_mask], y_train[val_mask]), config.batch_size, False, fold_seed
    )

    model = TemporalCNN(CNNConfig(channels, task, config.target_length, config.widths, config.kernels)).to(
        device
    )
    optimizer = torch.optim.Adam(model.parameters(), lr=config.lr, weight_decay=config.weight_decay)
    crit = loss_fn(task)

    best_metric, best_epoch, best_state, since_best = math.inf, 0, None, 0
    history: list[dict] = []
    epoch = 0
    for epoch in range(1, config.max_epochs + 1):
        model.train()
        total, count = 0.0, 0
        for xb, yb in train_loader:
            optimizer.zero_grad()
            loss = crit(model(xb.to(device)), yb.to(device)) + config.l2 * weight_penalty(model)
            if not torch.isfinite(loss):
                raise NonFiniteLoss(f"non-finite training loss at epoch {epoch}")
            loss.backward()
            optimizer.step()
            total += loss.item() * len(yb)
            count += len(yb)
        val_loss, val_metric = _evaluate(model, val_loader, task, target_scaler, device)
        if not (math.isfinite(val_loss) and math.isfinite(val_metric)):
            raise NonFiniteLoss(f"non-finite validation loss at epoch {epoch}")
        history.append(
            {"epoch": epoch, "train_loss": total / count, "val_loss": val_loss, "val_metric": val_metric}
        )
        if val_metric < best_metric - config.min_delta:
            best_metric, best_epoch, since_best = val_metric, epoch, 0
            best_state = copy.deepcopy(model.state_dict())
            if checkpoint_path is not None:
                checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
                torch.save({"epoch": epoch, "state_dict": best_state}, checkpoint_path)
        else:
            since_best += 1
            if since_best >= config.patience:
                break

    model.load_state_dict(best_state)
    model.eval()
    test_x = torch.from_numpy(
        np.ascontiguousarray(scale_sequences(x_test, scaler).transpose(0, 2, 1), dtype=np.float32)
    )
    with torch.no_grad():
        raw = model(test_x.to(device)).cpu().numpy().astype(np.float64)
    preds = target_scaler.inverse(raw) if task == "regression" else raw
    if not np.isfinite(preds).all():
        raise NonFiniteLoss("non-finite test predictions")
    return FoldOutput(
        test_predictions=preds,
        best_epoch=best_epoch,
        epochs_run=epoch,
        best_val_metric=best_metric,
        history=history,
        n_parameters=count_parameters(model),
        n_inner_train_subjects=len(set(groups_train[tr_mask])),
        n_val_subjects=len(val_subjects),
        runtime_s=time.perf_counter() - started,
        stopped_early=epoch < config.max_epochs,
        fitted_state={
            "channel_scaler": scaler.to_dict(),
            "target_scaler": {"mean": target_scaler.mean, "scale": target_scaler.scale}
            if task == "regression"
            else None,
        },
        val_subject_keys=list(val_subjects),
        state_dict=best_state,
    )


def load_checkpoint(path: Path, allowed_root: Path) -> dict:
    """Load a checkpoint this pipeline generated: inside ``allowed_root`` only, tensors only."""
    resolved = path.resolve()
    if not resolved.is_relative_to(allowed_root.resolve()):
        raise ValueError("refusing to load a checkpoint outside the run directory")
    return torch.load(resolved, map_location="cpu", weights_only=True)
