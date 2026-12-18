"""Benchmark evidence repository: validation and fail-closed behaviour (test-only fixtures)."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pytest
from benchmark_fixtures import (
    evidence_for,
    kimore_manifest,
    standard_evidence,
    uiprmd_manifest,
    write_index,
    write_run,
)

from app.benchmark.repository import BenchmarkRepository, EvidenceUnavailableError


def test_valid_fixtures_load_in_deterministic_order(tmp_path: Path) -> None:
    standard_evidence(tmp_path)
    runs = BenchmarkRepository(tmp_path).list_runs()
    assert [r.task_id for r in runs] == ["KIMORE_CTS_REGRESSION", "UIPRMD_M07_BINARY"]
    assert runs[1].coverage.n_subjects == 10 and runs[1].metrics["macro_f1"] == 0.5


@pytest.mark.parametrize(
    "override",
    [
        {"macro_f1": 0.5},
        {"recall_correct": 0.5},
        {"recall_suboptimal": 0.5},
    ],
)
def test_scores_must_match_pooled_confusion(tmp_path: Path, override: dict) -> None:
    manifest = uiprmd_manifest()
    metrics = manifest["metrics"]
    metrics.update(
        confusion_00=15,
        confusion_01=5,
        confusion_10=15,
        confusion_11=5,
        recall_correct=0.75,
        recall_suboptimal=0.25,
        macro_f1=(0.6 + 1 / 3) / 2,
    )
    folder = write_run(tmp_path, manifest)
    write_index(tmp_path, [folder])
    repo = BenchmarkRepository(tmp_path)
    assert len(repo.list_runs()) == 1
    metrics.update(override)
    write_run(tmp_path, manifest)
    assert repo.list_runs() == []


def test_absent_class_has_undefined_recall_and_zero_f1(tmp_path: Path) -> None:
    manifest = uiprmd_manifest()
    manifest["metrics"].update(
        confusion_00=0,
        confusion_01=0,
        confusion_10=0,
        confusion_11=40,
    )
    folder = write_run(tmp_path, manifest)
    write_index(tmp_path, [folder])
    repo = BenchmarkRepository(tmp_path)
    assert repo.list_runs() == []
    manifest["metrics"] = {k: v for k, v in manifest["metrics"].items() if not k.startswith("recall_correct")}
    write_run(tmp_path, manifest)
    assert len(repo.list_runs()) == 1


def test_empty_index_is_a_legitimate_empty_collection(tmp_path: Path) -> None:
    write_index(tmp_path, [])
    assert BenchmarkRepository(tmp_path).list_runs() == []


def test_real_repository_evidence_is_empty_and_readable() -> None:
    assert BenchmarkRepository().list_runs() == []


@pytest.mark.parametrize("broken", ["missing_root", "missing_index", "bad_index", "bad_registry"])
def test_unreadable_evidence_is_unavailable_not_empty(tmp_path: Path, broken: str) -> None:
    root = tmp_path / "evidence"
    if broken != "missing_root":
        write_index(root, [])
    if broken == "missing_index":
        (root / "p2" / "published_runs.json").unlink()
    if broken == "bad_index":
        (root / "p2" / "published_runs.json").write_text('{"runs": "not-a-list"}')
    if broken == "bad_registry":
        (root / "p2" / "permissions.json").write_text("{broken")
    with pytest.raises(EvidenceUnavailableError):
        BenchmarkRepository(root).list_runs()


@pytest.mark.parametrize(
    ("manifest", "reason"),
    [
        (uiprmd_manifest(status="FAILED"), "not_completed"),
        (uiprmd_manifest(is_synthetic=True), "synthetic_or_unflagged"),
        (uiprmd_manifest(task_id="SYNTHETIC_DEV"), "task_not_served"),
        (uiprmd_manifest(dataset="KIMORE"), "task_dataset_mismatch"),
        (uiprmd_manifest(permission_id="UNKNOWN"), "permission_not_granted"),
        (uiprmd_manifest(commit="not a commit"), "invalid_commit"),
        (uiprmd_manifest(seed="0"), "invalid_seed"),
        (uiprmd_manifest(limitations=[]), "missing_limitations"),
        (uiprmd_manifest(metrics={"macro_f1": 0.5}), "missing_required_metric"),
        (
            uiprmd_manifest(metrics={**uiprmd_manifest()["metrics"], "mae": 1.0}),
            "metric_not_valid_for_task",
        ),
        (
            kimore_manifest(permission_id="TEST-ONLY-KIMORE", metrics={"macro_f1": 0.5}),
            "missing_required_metric",
        ),
        (
            uiprmd_manifest(metrics={**uiprmd_manifest()["metrics"], "macro_f1_lower": 0.9}),
            "inconsistent_interval",
        ),
        (
            uiprmd_manifest(metrics={"macro_f1": 1.5, "macro_f1_lower": 1.2, "macro_f1_upper": 1.8}),
            "metric_out_of_range",
        ),
    ],
)
def test_invalid_records_are_excluded_with_reason(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, manifest: dict, reason: str
) -> None:
    folder = write_run(tmp_path, manifest)
    write_index(tmp_path, [folder])
    with caplog.at_level(logging.WARNING, logger="rehaverse.benchmark"):
        assert BenchmarkRepository(tmp_path).list_runs() == []
    assert [r.reason for r in caplog.records] == [reason]


def test_non_finite_metric_text_is_rejected(tmp_path: Path) -> None:
    folder = write_run(tmp_path, uiprmd_manifest())
    path = tmp_path / folder / "manifest.json"
    path.write_text(path.read_text().replace('"macro_f1": 0.5', '"macro_f1": NaN'))
    write_index(tmp_path, [folder])
    assert BenchmarkRepository(tmp_path).list_runs() == []


def test_evidence_mismatch_and_bad_coverage_are_rejected(tmp_path: Path) -> None:
    m1 = uiprmd_manifest("run_a/logreg")
    m2 = uiprmd_manifest("run_b/logreg")
    f1 = write_run(tmp_path, m1, evidence_for(m1, split_id="other_split"))
    f2 = write_run(
        tmp_path, m2, evidence_for(m2, coverage={"n_recordings": 4, "n_subjects": 9, "n_folds": 5})
    )
    write_index(tmp_path, [f1, f2])
    assert BenchmarkRepository(tmp_path).list_runs() == []


def test_duplicate_run_ids_exclude_every_copy(tmp_path: Path) -> None:
    folder = write_run(tmp_path, uiprmd_manifest())
    write_index(tmp_path, [folder, folder])
    assert BenchmarkRepository(tmp_path).list_runs() == []


def test_folder_must_match_run_id_and_not_be_listed_if_absent(tmp_path: Path) -> None:
    folder = write_run(tmp_path, uiprmd_manifest())
    renamed = tmp_path / "other_name"
    (tmp_path / folder).rename(renamed)
    write_index(tmp_path, ["other_name", "never_written"])
    assert BenchmarkRepository(tmp_path).list_runs() == []


def test_unlisted_folders_are_never_served(tmp_path: Path) -> None:
    write_run(tmp_path, uiprmd_manifest())
    write_index(tmp_path, [])
    assert BenchmarkRepository(tmp_path).list_runs() == []
    assert json.loads((tmp_path / "p2" / "published_runs.json").read_text())["runs"] == []


@pytest.mark.parametrize("count", [3, 4])
def test_limitations_count_boundary(tmp_path: Path, count: int) -> None:
    manifest = uiprmd_manifest()
    notes = manifest["limitations"]
    notes.extend(
        [
            "Intervals: subject-cluster bootstrap over fixed out-of-fold predictions; "
            "retraining variability not included.",
            f"Dataset version: {manifest['dataset_version']}; format verified as recorded in "
            "DATA_ACCESS_AND_PROVENANCE.md.",
        ]
    )
    if count == 4:
        notes.append(notes[0])  # still approved wording, only the count differs
    write_index(tmp_path, [write_run(tmp_path, manifest)])
    assert len(notes) == count
    assert len(BenchmarkRepository(tmp_path).list_runs()) == (1 if count == 3 else 0)


@pytest.mark.parametrize(
    ("interval", "accepted"),
    [
        ({"rmse": 2.5, "rmse_lower": 2, "rmse_upper": 3}, True),
        ({"rmse_lower": 2, "rmse_upper": 3}, False),
        ({"rmse": 2.5, "rmse_lower": 2}, False),
        ({"rmse": 2.5, "rmse_upper": 3}, False),
        ({"rmse": 2.5, "rmse_lower": 3, "rmse_upper": 2}, False),
        ({"rmse": 3.5, "rmse_lower": 2, "rmse_upper": 3}, False),
        ({"rmse": 1.5, "rmse_lower": 2, "rmse_upper": 3}, False),
        ({"rmse": 2.5, "rmse_lower": 2, "rmse_upper": "3"}, False),
    ],
)
def test_optional_interval_needs_point_and_both_bounds(
    tmp_path: Path, interval: dict, accepted: bool
) -> None:
    manifest = kimore_manifest(permission_id="TEST-ONLY-KIMORE")
    manifest["metrics"] = {k: v for k, v in manifest["metrics"].items() if not k.startswith("rmse")}
    manifest["metrics"].update(interval)
    write_index(tmp_path, [write_run(tmp_path, manifest)])
    assert bool(BenchmarkRepository(tmp_path).list_runs()) is accepted
