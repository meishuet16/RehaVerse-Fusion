"""Mapping of validated evidence to the unchanged BenchmarkRun contract (test-only fixtures)."""

from __future__ import annotations

from pathlib import Path

from benchmark_fixtures import TEST_LIMITATION, TEST_VERSION, standard_evidence

from app.benchmark.mapping import api_metric_name, to_benchmark_run
from app.benchmark.repository import BenchmarkRepository
from app.contracts.models import BenchmarkRun

CONTRACT_FIELDS = {
    "run_id",
    "task_id",
    "dataset",
    "dataset_version",
    "split_id",
    "model",
    "commit",
    "seed",
    "metrics",
    "coverage",
    "status",
    "artifact_ref",
    "limitations",
}


def test_contract_shape_is_unchanged() -> None:
    assert set(BenchmarkRun.model_fields) == CONTRACT_FIELDS


def test_metric_names_are_stable() -> None:
    assert api_metric_name("mae") == "mae"
    assert api_metric_name("mae_lower") == "mae_ci_lower"
    assert api_metric_name("recall_correct_upper") == "recall_correct_ci_upper"


def test_mapping_uses_only_verified_values(tmp_path: Path) -> None:
    standard_evidence(tmp_path)
    kimore, uiprmd = (to_benchmark_run(r) for r in BenchmarkRepository(tmp_path).list_runs())
    assert kimore.metrics == {
        "mae": 2.0,
        "mae_ci_lower": 1.0,
        "mae_ci_upper": 3.0,
        "rmse": 2.5,
        "rmse_ci_lower": 1.5,
        "rmse_ci_upper": 3.5,
    }
    assert "macro_f1" not in kimore.metrics and "mae" not in uiprmd.metrics
    assert set(uiprmd.metrics) == {
        "macro_f1",
        "macro_f1_ci_lower",
        "macro_f1_ci_upper",
        "recall_correct",
        "recall_correct_ci_lower",
        "recall_correct_ci_upper",
    }  # no recall_suboptimal in the fixture -> none invented
    assert uiprmd.coverage == "40 recordings from 10 subjects, 5 subject-grouped out-of-fold test folds"
    assert uiprmd.artifact_ref == "docs/experiments/uiprmd_test_run__logreg/"
    assert uiprmd.dataset_version == TEST_VERSION and uiprmd.limitations == [TEST_LIMITATION]
    assert uiprmd.status == "COMPLETED"
    assert BenchmarkRun.model_validate(uiprmd.model_dump()) == uiprmd
    assert str(tmp_path) not in uiprmd.model_dump_json()
