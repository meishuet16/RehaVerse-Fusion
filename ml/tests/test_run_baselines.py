"""Baseline runner tests on synthetic, development-only data."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training"))

import run_baselines as runner

from datasets import synthetic


def _rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_synthetic_smoke_completes_with_full_coverage(tmp_path):
    art = tmp_path / "art"
    assert runner.main(["--task", "synthetic", "--artifact-root", str(art), "--run-id", "r1"]) == 0
    for model in ("majority_class", "logreg"):
        manifest = json.loads((art / "r1" / model / "manifest.json").read_text())
        assert manifest["status"] == "COMPLETED" and manifest["is_synthetic"] is True
        assert manifest["metrics"] == {}  # runner never reports metrics
        rows = _rows(art / "r1" / model / "predictions.csv")
        assert len(rows) == 48 and len({r["recording_key"] for r in rows}) == 48
        for fold in {r["fold"] for r in rows}:
            test_subjects = {r["subject_key"] for r in rows if r["fold"] == fold}
            other = {r["subject_key"] for r in rows if r["fold"] != fold}
            assert not test_subjects & other
    config = json.loads((art / "r1" / "run_config.json").read_text())
    assert config["split_source"].startswith("built in memory") and config["code"]["ml_source_sha256"]
    assert (art / "r1" / "logreg" / "tuning.json").exists()


def test_runner_is_deterministic(tmp_path):
    art = tmp_path / "art"
    runner.main(["--task", "synthetic", "--artifact-root", str(art), "--run-id", "a"])
    runner.main(["--task", "synthetic", "--artifact-root", str(art), "--run-id", "b"])
    assert _rows(art / "a" / "logreg" / "predictions.csv") == _rows(art / "b" / "logreg" / "predictions.csv")


def test_run_ids_are_immutable(tmp_path):
    art = tmp_path / "art"
    assert runner.main(["--task", "synthetic", "--artifact-root", str(art), "--run-id", "x"]) == 0
    assert (
        runner.main(["--task", "synthetic", "--artifact-root", str(art), "--run-id", "x"])
        == runner.EXIT_REFUSED
    )


def test_failure_is_recorded_as_failed_without_predictions(tmp_path, monkeypatch):
    def boom(*_a, **_k):
        raise RuntimeError("injected")

    monkeypatch.setattr(runner.feature_models, "fit_logreg", boom)
    art = tmp_path / "art"
    assert (
        runner.main(["--task", "synthetic", "--artifact-root", str(art), "--run-id", "f"])
        == runner.EXIT_FAILED
    )
    manifest = json.loads((art / "f" / "logreg" / "manifest.json").read_text())
    assert manifest["status"] == "FAILED" and "injected" in manifest["error"]
    assert not (art / "f" / "logreg" / "predictions.csv").exists()
    assert json.loads((art / "f" / "majority_class" / "manifest.json").read_text())["status"] == "COMPLETED"


def test_real_tasks_refuse_without_permission_and_report_unavailable(tmp_path):
    assert runner.main(["--task", "uiprmd", "--data-root", str(tmp_path)]) == runner.EXIT_REFUSED
    args = ["--task", "kimore", "--data-root", str(tmp_path), "--permission-id", "X"]
    assert runner.main(args) == runner.EXIT_REFUSED


def test_fixture_cannot_be_used_as_real_even_with_grant(tmp_path):
    synthetic.write_uiprmd_tree(tmp_path / "raw" / "uiprmd", subjects=10, episodes=2, frames=15)
    base = ["--task", "uiprmd", "--data-root", str(tmp_path), "--permission-id", "TEST-FIXTURE"]
    grant = {
        "permission_id": "TEST-FIXTURE",
        "status": "GRANTED",
        "dataset": "UIPRMD",
        "dataset_version": "test",
        "schema_verified": True,
        "dataset_fingerprint": "fake",
        "evidence": "SYNTHETIC",
    }
    (tmp_path / "training_permissions.json").write_text(json.dumps({"records": [grant]}))
    assert runner.main([*base, "--artifact-root", str(tmp_path / "a")]) == runner.EXIT_REFUSED
    assert not (tmp_path / "a").exists()


def test_models_must_match_task(tmp_path):
    args = ["--task", "synthetic", "--models", "ridge", "--artifact-root", str(tmp_path)]
    assert runner.main(args) == runner.EXIT_REFUSED


@pytest.mark.parametrize("bad_task_flag", [False])
def test_synthetic_manifest_task_requires_synthetic_flag(bad_task_flag):
    from common.manifest import ManifestError, RunManifest

    base = {
        "run_id": "x",
        "task_id": "SYNTHETIC_DEV",
        "dataset": "SYNTHETIC_DEV",
        "dataset_version": "dev",
        "permission_id": "synthetic-dev",
        "split_id": "s",
        "model": "m",
        "commit": "c",
        "seed": 0,
        "status": "PLANNED",
        "is_synthetic": bad_task_flag,
    }
    with pytest.raises(ManifestError, match="SYNTHETIC_DEV"):
        RunManifest.from_dict(base)
