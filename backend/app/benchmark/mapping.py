"""Map validated evidence to the shared ``BenchmarkRun`` contract (unchanged). Owner: P2.

API metric names (stable; ``ml/`` publishes ``<name>_lower`` / ``<name>_upper``):

* ``KIMORE_CTS_REGRESSION``: ``mae``, ``mae_ci_lower``, ``mae_ci_upper`` (always);
  optionally ``rmse`` (+ CI), ``mean_signed_error``, ``mae_subject_weighted``.
* ``UIPRMD_M07_BINARY``: ``macro_f1``, ``macro_f1_ci_lower``, ``macro_f1_ci_upper``
  (always); ``recall_correct`` / ``recall_suboptimal`` (+ CI) when the class was present.

The CIs are 95% subject-cluster bootstrap percentile intervals over fixed
out-of-fold predictions. MAE is in original cTS units. KIMORE and UI-PRMD
metrics are on different scales and must never share an axis.

``coverage`` is a plain human-readable sentence built from verified counts,
because the contract types it as a string. No structured data is packed into
it. ``artifact_ref`` is the repository-relative folder of the published
evidence, never a local path.
Pooled confusion_00 through confusion_11 are counts by true row and predicted column.
Fold and residual detail is
**not** exposed: that would need a contract change, proposed in
``backend/app/benchmark/README.md``.
"""

from __future__ import annotations

from app.benchmark.repository import PublishedRun
from app.contracts.models import BenchmarkRun

ARTIFACT_PREFIX = "docs/experiments/"


def api_metric_name(name: str) -> str:
    if name.endswith("_lower"):
        return name.removesuffix("_lower") + "_ci_lower"
    if name.endswith("_upper"):
        return name.removesuffix("_upper") + "_ci_upper"
    return name


def coverage_text(run: PublishedRun) -> str:
    c = run.coverage
    return (
        f"{c.n_recordings} recordings from {c.n_subjects} subjects, "
        f"{c.n_folds} subject-grouped out-of-fold test folds"
    )


def to_benchmark_run(run: PublishedRun) -> BenchmarkRun:
    return BenchmarkRun(
        run_id=run.run_id,
        task_id=run.task_id,
        dataset=run.dataset,
        dataset_version=run.dataset_version,
        split_id=run.split_id,
        model=run.model,
        commit=run.commit,
        seed=run.seed,
        metrics={api_metric_name(k): v for k, v in sorted(run.metrics.items())},
        coverage=coverage_text(run),
        status=run.status,
        artifact_ref=f"{ARTIFACT_PREFIX}{run.folder}/",
        limitations=list(run.limitations),
    )
