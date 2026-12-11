"""Lightweight ML workspace tests — no datasets, GPU, or model weights required."""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from common.manifest import ManifestError, RunManifest
from common.splits import SplitLeakageError, validate_subject_folds

BASE = {
    "run_id": "example",
    "task_id": "KIMORE_CTS_REGRESSION",
    "dataset": "KIMORE",
    "dataset_version": "unverified",
    "permission_id": "pending",
    "split_id": "folds-v0",
    "model": "train_fold_mean",
    "commit": "0000000",
    "seed": 0,
    "status": "PLANNED",
    "is_synthetic": False,
}


def test_planned_run_without_metrics_is_valid() -> None:
    RunManifest.from_dict(BASE)


def test_metrics_are_rejected_for_runs_that_did_not_complete() -> None:
    with pytest.raises(ManifestError, match="COMPLETED"):
        RunManifest.from_dict({**BASE, "metrics": {"mae": 1.0}})


def test_non_finite_metrics_are_rejected() -> None:
    with pytest.raises(ManifestError, match="finite"):
        RunManifest.from_dict({**BASE, "status": "COMPLETED", "metrics": {"mae": math.nan}})


def test_unknown_task_is_rejected() -> None:
    with pytest.raises(ManifestError, match="task_id"):
        RunManifest.from_dict({**BASE, "task_id": "KIMORE_AND_UIPRMD_MERGED"})


def test_synthetic_runs_must_be_labelled() -> None:
    with pytest.raises(ManifestError, match="synthetic"):
        RunManifest.from_dict({**BASE, "is_synthetic": True})
    RunManifest.from_dict({**BASE, "is_synthetic": True, "limitations": ["Synthetic logic check only."]})


def test_missing_fields_are_reported() -> None:
    with pytest.raises(ManifestError, match="permission_id"):
        RunManifest.from_dict({k: v for k, v in BASE.items() if k != "permission_id"})


def test_subject_folds_without_leakage_pass() -> None:
    validate_subject_folds({"f1": ["s1", "s2"], "f2": ["s3"]}, expected_folds=2)


def test_subject_leakage_is_detected() -> None:
    with pytest.raises(SplitLeakageError):
        validate_subject_folds({"f1": ["s1"], "f2": ["s1"]})


def test_workspace_contains_no_data_files() -> None:
    root = Path(__file__).resolve().parents[1]
    blocked = {".csv", ".npy", ".npz", ".mat", ".pt", ".pth", ".ckpt", ".mp4", ".avi"}
    tracked_dirs = [p for p in root.iterdir() if p.is_dir() and p.name not in {"data", "artifacts", ".venv"}]
    offenders = [p for d in tracked_dirs for p in d.rglob("*") if p.suffix.lower() in blocked]
    assert offenders == []
