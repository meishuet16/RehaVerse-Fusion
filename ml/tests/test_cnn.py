"""Neural pipeline tests (full research environment: needs PyTorch).

CI installs only requirements-ci.txt, so this module is reported as SKIPPED
there; run it with the full environment:

    .venv/Scripts/python -m pytest -m torch
"""

from __future__ import annotations

import csv
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch", reason="full research environment (requirements.txt) required")
pytestmark = pytest.mark.torch

from datasets import synthetic
from models.cnn import CNNConfig, TemporalCNN, count_parameters, loss_fn
from training import cnn_trainer
from training.sequence_data import SequenceTensorDataset, TargetScaler, make_loader, seed_everything

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training"))
import run_cnn

FAST = cnn_trainer.TrainConfig(max_epochs=6, patience=2, batch_size=8, validation_fraction=0.25)


def test_shapes_outputs_and_parameter_count():
    for task in ("regression", "binary"):
        model = TemporalCNN(CNNConfig(66, task))
        out = model(torch.zeros(4, 66, 128))
        assert out.shape == (4,)
    assert count_parameters(TemporalCNN(CNNConfig(66, "binary"))) == 16865
    assert isinstance(loss_fn("regression"), torch.nn.MSELoss)
    assert isinstance(loss_fn("binary"), torch.nn.BCEWithLogitsLoss)


@pytest.mark.parametrize("shape", [(4, 65, 128), (4, 66, 100), (66, 128)])
def test_invalid_channels_or_length_rejected(shape):
    with pytest.raises(ValueError):
        TemporalCNN(CNNConfig(66, "binary"))(torch.zeros(*shape))


def test_invalid_configs_rejected():
    with pytest.raises(ValueError):
        CNNConfig(66, "multiclass").validate()
    with pytest.raises(ValueError):
        cnn_trainer.TrainConfig(max_epochs=500).validate()


def test_finite_loss_gradients_and_optimisation_step():
    seed_everything(0)
    model = TemporalCNN(CNNConfig(6, "regression"))
    x, y = torch.randn(8, 6, 128), torch.randn(8)
    opt = torch.optim.Adam(model.parameters(), lr=1e-2)
    losses = []
    for _ in range(5):
        opt.zero_grad()
        loss = loss_fn("regression")(model(x), y)
        loss.backward()
        assert all(torch.isfinite(p.grad).all() for p in model.parameters())
        opt.step()
        losses.append(loss.item())
    assert losses[-1] < losses[0]


def test_seeded_initialisation_and_loader_are_deterministic():
    seed_everything(3)
    a = TemporalCNN(CNNConfig(6, "binary")).head.weight.clone()
    seed_everything(3)
    b = TemporalCNN(CNNConfig(6, "binary")).head.weight.clone()
    assert torch.equal(a, b)
    ds = SequenceTensorDataset(np.random.default_rng(0).normal(size=(10, 128, 6)), np.arange(10.0), 128, 6)
    order = [[float(v) for v in yb] for _, yb in make_loader(ds, 4, True, 5)]
    assert order == [[float(v) for v in yb] for _, yb in make_loader(ds, 4, True, 5)]
    with pytest.raises(ValueError):
        SequenceTensorDataset(np.zeros((3, 128, 5)), np.zeros(3), 128, 6)


def test_target_scaler_round_trip_and_training_only():
    ts = TargetScaler.fit(np.array([10.0, 20.0, 30.0]))
    np.testing.assert_allclose(ts.inverse(ts.transform([5.0, 50.0])), [5.0, 50.0])
    assert ts.mean == 20.0


def test_validation_subjects_come_from_training_only_and_are_deterministic():
    subjects = [f"s{i}" for i in range(8)]
    v1 = cnn_trainer.choose_validation_subjects(subjects, 0.25, 1)
    assert v1 == cnn_trainer.choose_validation_subjects(list(reversed(subjects)), 0.25, 1)
    assert len(v1) == 2 and set(v1) <= set(subjects)
    with pytest.raises(cnn_trainer.InnerValidationInfeasible):
        cnn_trainer.choose_validation_subjects(["only"], 0.25, 1)


def _fold_data(n_subjects=8, per=4, task="binary"):
    rng = np.random.default_rng(0)
    groups = np.repeat([f"g{i}" for i in range(n_subjects)], per)
    y = np.tile([0, 1], n_subjects * per // 2).astype(float)
    if task == "regression":
        y = rng.uniform(10, 40, size=len(groups))
    x = rng.normal(size=(len(groups), 128, 6)) + y[:, None, None] * 0.01
    return x, y, groups


def test_early_stopping_restores_best_checkpoint(tmp_path):
    x, y, groups = _fold_data()
    out = cnn_trainer.train_fold(x, y, groups, x[:3], "binary", FAST, 0, checkpoint_path=tmp_path / "best.pt")
    metrics = [h["val_metric"] for h in out.history]
    assert out.best_epoch == int(np.argmin(metrics)) + 1
    assert out.epochs_run == len(out.history) <= FAST.max_epochs
    saved = cnn_trainer.load_checkpoint(tmp_path / "best.pt", tmp_path)
    assert saved["epoch"] == out.best_epoch
    for k, v in out.state_dict.items():
        assert torch.equal(saved["state_dict"][k], v)
    with pytest.raises(ValueError, match="outside"):
        cnn_trainer.load_checkpoint(tmp_path / "best.pt", tmp_path / "other")


def test_regression_predictions_are_in_original_units():
    x, y, groups = _fold_data(task="regression")
    out = cnn_trainer.train_fold(x, y, groups, x[:5], "regression", FAST, 0)
    assert out.test_predictions.shape == (5,) and np.isfinite(out.test_predictions).all()
    assert 0 < out.test_predictions.mean() < 60  # back on the cTS-like scale, not standardised
    assert out.fitted_state["target_scaler"]["mean"] > 5


def test_binary_fold_fails_explicitly_when_validation_lacks_a_class():
    x, y, groups = _fold_data()
    y = np.where(np.isin(groups, ["g0", "g1", "g2", "g3", "g4", "g5", "g6", "g7"]), 0.0, 1.0)
    with pytest.raises(cnn_trainer.InnerValidationInfeasible):
        cnn_trainer.train_fold(x, y, groups, x[:2], "binary", FAST, 0)


def _fast_config(tmp_path) -> Path:
    raw = json.loads((run_cnn.DEFAULT_CONFIG).read_text())
    raw.update({"max_epochs": 4, "patience": 2})
    path = tmp_path / "cnn_fast.json"
    path.write_text(json.dumps(raw))
    return path


def test_cli_full_run_coverage_and_isolation(tmp_path):
    cfg = _fast_config(tmp_path)
    art = tmp_path / "art"
    assert (
        run_cnn.main(
            ["--task", "synthetic", "--config", str(cfg), "--artifact-root", str(art), "--run-id", "c"]
        )
        == 0
    )
    manifest = json.loads((art / "c" / "cnn1d" / "manifest.json").read_text())
    assert manifest["status"] == "COMPLETED" and manifest["is_synthetic"] and manifest["metrics"] == {}
    with (art / "c" / "cnn1d" / "predictions.csv").open() as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 48 and len({r["recording_key"] for r in rows}) == 48
    fold0 = json.loads((art / "c" / "cnn1d" / "fold0" / "fold_result.json").read_text())
    assert fold0["n_parameters"] == count_parameters(TemporalCNN(CNNConfig(12, "binary")))
    assert (art / "c" / "cnn1d" / "fold0" / "best.pt").exists()


def test_cli_single_fold_then_resume(tmp_path):
    cfg = _fast_config(tmp_path)
    art = tmp_path / "art"
    base = ["--task", "synthetic", "--config", str(cfg), "--artifact-root", str(art)]
    assert run_cnn.main([*base, "--run-id", "r", "--folds", "fold0"]) == 0
    manifest = json.loads((art / "r" / "cnn1d" / "manifest.json").read_text())
    assert manifest["status"] == "RUNNING" and len(manifest["pending_folds"]) == 4
    assert not (art / "r" / "cnn1d" / "predictions.csv").exists()
    assert run_cnn.main([*base, "--resume", "r"]) == 0
    assert json.loads((art / "r" / "cnn1d" / "manifest.json").read_text())["status"] == "COMPLETED"
    assert run_cnn.main([*base, "--resume", "r", "--seed", "9"]) == run_cnn.EXIT_REFUSED  # changed inputs


def test_cli_failure_is_recorded(tmp_path, monkeypatch):
    def boom(*_a, **_k):
        raise cnn_trainer.NonFiniteLoss("injected")

    monkeypatch.setattr(run_cnn.cnn_trainer, "train_fold", boom)
    art = tmp_path / "art"
    code = run_cnn.main(
        [
            "--task",
            "synthetic",
            "--config",
            str(_fast_config(tmp_path)),
            "--artifact-root",
            str(art),
            "--run-id",
            "f",
        ]
    )
    assert code == run_cnn.EXIT_FAILED
    manifest = json.loads((art / "f" / "cnn1d" / "manifest.json").read_text())
    assert manifest["status"] == "FAILED" and "injected" in manifest["error"]


def test_real_task_refused_without_permission(tmp_path):
    assert run_cnn.main(["--task", "uiprmd", "--data-root", str(tmp_path)]) == run_cnn.EXIT_REFUSED
    assert (
        run_cnn.main(["--task", "kimore", "--data-root", str(tmp_path), "--permission-id", "X"])
        == run_cnn.EXIT_REFUSED
    )


def test_synthetic_inputs_are_marked():
    recs = synthetic.make_recordings(n_subjects=2, per_subject=1)
    assert all(r.is_synthetic for r in recs)
    assert replace(recs[0]).is_synthetic


def test_regularisation_and_architecture():
    model = TemporalCNN(CNNConfig(3, "regression"))
    assert [m.kernel_size for m in model.features if isinstance(m, torch.nn.Conv1d)] == [(5,), (3,)]
    assert model.features(torch.zeros(2, 3, 128)).shape == (2, 64, 64)
    model.head.weight.requires_grad_(False)
    cnn_trainer.weight_penalty(model).backward()
    for name, p in model.named_parameters():
        if name.endswith("bias") or not p.requires_grad:
            assert p.grad is None
        else:
            torch.testing.assert_close(p.grad, 2 * p)
    with pytest.raises(ValueError):
        replace(FAST, weight_decay=0.01).validate()


def test_small_validation_changes_do_not_reset_patience(monkeypatch):
    values = iter([1.0, 0.99999, 0.99998])
    monkeypatch.setattr(cnn_trainer, "_evaluate", lambda *_: (1.0, next(values)))
    x, y, g = _fold_data()
    out = cnn_trainer.train_fold(x, y, g, x[:1], "binary", FAST, 7, held_out=["g1"])
    assert (out.best_epoch, out.epochs_run, out.val_subject_keys) == (1, 3, ["g1"])


def test_synthetic_regression_all_models_share_verified_folds(tmp_path):
    import run_baselines

    from scripts import p2_evaluate

    common = ["--task", "synthetic_regression", "--artifact-root", str(tmp_path)]
    assert run_baselines.main([*common, "--run-id", "base"]) == 0
    assert run_cnn.main([*common, "--run-id", "conv", "--config", str(_fast_config(tmp_path))]) == 0
    paths = [tmp_path / p for p in ("base/train_fold_mean", "base/ridge", "conv/cnn1d")]
    out = tmp_path / "evaluation.json"
    args = ["evaluate", "--runs", *map(str, paths), "--out", str(out), "--n-boot", "100"]
    assert p2_evaluate.main(args) == 0
    report = json.loads(out.read_text())
    assert report["is_synthetic"] and report["coverage"]["n_recordings"] == 48
    assert all(len(m["per_fold"]) == 5 for m in report["models"].values())
    for folder in paths:
        csvfile = folder / "predictions.csv"
        csvfile.write_text("\n".join(csvfile.read_text().splitlines()[:-1]))
    assert p2_evaluate.main(args) == p2_evaluate.EXIT_NOT_COMPARABLE
