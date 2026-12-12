"""Test-only benchmark evidence builders (P2).

Everything written here is a **fabricated test fixture** in a pytest temporary
directory. Values are arbitrary, the dataset version and permission ID say
TEST-ONLY, and nothing is a real result or is written to ``docs/``.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

TEST_PERMISSION = "TEST-ONLY-PERMISSION"
TEST_VERSION = "SYNTHETIC-TEST-FIXTURE"
TEST_LIMITATION = (
    "Research benchmark on a public dataset; not a clinical assessment, diagnosis or webcam result."
)


def uiprmd_manifest(run_id: str = "uiprmd_test_run/logreg", **overrides: Any) -> dict[str, Any]:
    manifest: dict[str, Any] = {
        "run_id": run_id,
        "task_id": "UIPRMD_M07_BINARY",
        "dataset": "UIPRMD",
        "dataset_version": TEST_VERSION,
        "permission_id": TEST_PERMISSION,
        "split_id": "uiprmd_m07_subject5fold_v1",
        "model": run_id.rsplit("/", 1)[-1],
        "commit": "0123456789abcdef0123456789abcdef01234567",
        "seed": 0,
        "status": "COMPLETED",
        "is_synthetic": False,
        "metrics": {
            "macro_f1": 0.5,
            "macro_f1_lower": 0.25,
            "macro_f1_upper": 0.75,
            "recall_correct": 0.5,
            "recall_correct_lower": 0.25,
            "recall_correct_upper": 0.75,
        },
        "limitations": [TEST_LIMITATION],
    }
    manifest.update(overrides)
    return manifest


def kimore_manifest(run_id: str = "kimore_test_run/ridge", **overrides: Any) -> dict[str, Any]:
    manifest = uiprmd_manifest(
        run_id,
        task_id="KIMORE_CTS_REGRESSION",
        dataset="KIMORE",
        split_id="kimore_ex1_subject5fold_v1",
        metrics={
            "mae": 2.0,
            "mae_lower": 1.0,
            "mae_upper": 3.0,
            "rmse": 2.5,
            "rmse_lower": 1.5,
            "rmse_upper": 3.5,
        },
    )
    manifest.update(overrides)
    return manifest


def evidence_for(manifest: dict[str, Any], **overrides: Any) -> dict[str, Any]:
    evidence: dict[str, Any] = {
        "dataset_fingerprint": "a" * 64,
        "split_hash": "b" * 64,
        "publish_version": "publish-v2",
        "evaluation_version": "regmetrics-v1" if manifest.get("dataset") == "KIMORE" else "clsmetrics-v1",
        "manifest_sha256": hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest(),
        "task_id": manifest.get("task_id"),
        "split_id": manifest.get("split_id"),
        "coverage": {"n_recordings": 40, "n_subjects": 10, "n_folds": 5},
        "findings": ["TEST FIXTURE ONLY"],
    }
    evidence.update(overrides)
    return evidence


def write_run(root: Path, manifest: dict[str, Any], evidence: dict[str, Any] | None = None) -> str:
    folder = str(manifest["run_id"]).replace("/", "__")
    target = root / folder
    target.mkdir(parents=True, exist_ok=True)
    (target / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (target / "evidence.json").write_text(json.dumps(evidence or evidence_for(manifest)), encoding="utf-8")
    return folder


def write_index(root: Path, folders: list[str], permissions: list[dict[str, Any]] | None = None) -> None:
    p2 = root / "p2"
    p2.mkdir(parents=True, exist_ok=True)
    (p2 / "published_runs.json").write_text(json.dumps({"runs": folders}), encoding="utf-8")
    if permissions is None:
        permissions = [
            {"permission_id": TEST_PERMISSION, "dataset": "UIPRMD", "status": "GRANTED"},
            {"permission_id": "TEST-ONLY-KIMORE", "dataset": "KIMORE", "status": "GRANTED"},
        ]
    (p2 / "permissions.json").write_text(json.dumps({"records": permissions}), encoding="utf-8")


def standard_evidence(root: Path) -> list[str]:
    """One valid UI-PRMD and one valid KIMORE test fixture, allowlisted."""
    folders = [
        write_run(root, uiprmd_manifest()),
        write_run(root, kimore_manifest(permission_id="TEST-ONLY-KIMORE")),
    ]
    write_index(root, folders)
    return folders
