"""Read-only, bounded repository of published aggregate benchmark evidence. Owner: P2.

Sources (all inside one evidence root, by default ``docs/experiments/``):

* ``p2/published_runs.json``: the **allowlist index** ``{"runs": ["<folder>", ...]}``.
  Only folders named here are read, and adding one is a reviewed commit.
* ``p2/permissions.json``: the permission registry written for ``ml/``. A run is
  served only if its ``permission_id`` is ``GRANTED`` there for the same dataset.
* ``<folder>/manifest.json`` and ``<folder>/evidence.json``: written by
  ``ml/scripts/p2_evaluate.py publish``.

What is never read: ``ml/data``, ``ml/artifacts``, model weights, predictions,
user sessions or any path a client supplies. Clients only ever choose a
``run_id``, which is looked up among the already-validated records.

Path safety: folder names must match ``SAFE_NAME``; every file must resolve
inside the root; symlinks are refused; files are capped at ``MAX_FILE_BYTES``
and the index at ``MAX_RUNS`` entries.

Fail-closed: a missing or malformed index or registry raises
``EvidenceUnavailableError`` (served as 503). That is different from a valid,
empty index, which yields no runs. A single invalid record is excluded and
logged with a reason code only, never with its contents. Records sharing a
``run_id`` are all excluded.

No ML libraries are imported here: the checks are plain Python.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger("rehaverse.benchmark")

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_EVIDENCE_ROOT = REPO_ROOT / "docs" / "experiments"
INDEX_FILE = ("p2", "published_runs.json")
REGISTRY_FILE = ("p2", "permissions.json")
RECORD_FILES = ("manifest.json", "evidence.json")

MAX_FILE_BYTES = 256 * 1024
MAX_RUNS = 200
SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$")
SAFE_RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,199}$")
COMMIT = re.compile(r"^[0-9a-f]{7,40}$")

# Task -> dataset, and the metric names ml/evaluation/publish.py writes for it.
TASK_DATASET = {"KIMORE_CTS_REGRESSION": "KIMORE", "UIPRMD_M07_BINARY": "UIPRMD"}
MATRIX = {"confusion_00", "confusion_01", "confusion_10", "confusion_11"}
_CI = ("", "_lower", "_upper")
TASK_METRICS: dict[str, dict[str, frozenset[str]]] = {
    "KIMORE_CTS_REGRESSION": {
        "required": frozenset(f"mae{s}" for s in _CI),
        "allowed": frozenset(
            [f"mae{s}" for s in _CI]
            + [f"rmse{s}" for s in _CI]
            + ["mean_signed_error", "mae_subject_weighted"]
        ),
    },
    "UIPRMD_M07_BINARY": {
        "required": frozenset(f"macro_f1{s}" for s in _CI),
        "allowed": frozenset(
            [f"macro_f1{s}" for s in _CI]
            + [f"recall_correct{s}" for s in _CI]
            + sorted(MATRIX)
            + [f"recall_suboptimal{s}" for s in _CI]
        ),
    },
}


class EvidenceUnavailableError(Exception):
    """The evidence index or registry is missing, unreadable or malformed."""


class RecordRejected(Exception):  # an exclusion reason, not a program fault
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Coverage:
    n_recordings: int
    n_subjects: int
    n_folds: int


@dataclass(frozen=True)
class PublishedRun:
    folder: str
    run_id: str
    task_id: str
    dataset: str
    dataset_version: str
    split_id: str
    model: str
    commit: str
    seed: int
    status: str
    metrics: dict[str, float]
    coverage: Coverage
    limitations: tuple[str, ...]
    dataset_fingerprint: str
    split_hash: str


def _inside(root: Path, *parts: str) -> Path:
    """Resolve a path under ``root`` and refuse symlinks or escapes."""
    candidate = root.joinpath(*parts)
    step = candidate
    while step != root:
        if step.is_symlink() or step.is_junction():
            raise RecordRejected("symlink")
        if step.parent == step:
            raise RecordRejected("outside_root")
        step = step.parent
    resolved = candidate.resolve()
    if resolved != root and root not in resolved.parents:
        raise RecordRejected("outside_root")
    return resolved


def _read_json(root: Path, *parts: str) -> Any:
    try:
        return _load_json(root, *parts)
    except (OSError, RecursionError, ValueError) as exc:
        raise RecordRejected("unreadable") from exc


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise RecordRejected("duplicate_json_field")
    return obj


def _load_json(root: Path, *parts: str) -> Any:
    path = _inside(root, *parts)
    if not path.is_file():
        raise RecordRejected("missing_file")
    if path.stat().st_size > MAX_FILE_BYTES:
        raise RecordRejected("file_too_large")
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_fields)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RecordRejected("malformed_json") from exc


def _str(obj: dict, key: str) -> str:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise RecordRejected(f"invalid_{key}")
    return value


def _positive_int(obj: dict, key: str) -> int:
    value = obj.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise RecordRejected(f"invalid_coverage_{key}")
    return value


def _check_pooled_scores(metrics: dict[str, float]) -> None:
    """Check published points against true rows, using clsmetrics-v1 zero support rules."""
    errors = metrics["confusion_01"] + metrics["confusion_10"]
    macro_f1 = 0.0
    for i, label in enumerate(("correct", "suboptimal")):
        hits = metrics[f"confusion_{i}{i}"]
        support = hits + metrics[f"confusion_{i}{1 - i}"]
        recall = metrics.get(f"recall_{label}")
        if recall is not None and (not support or not math.isclose(recall, hits / support)):
            raise RecordRejected("inconsistent_recall")
        if hits:
            macro_f1 += hits / (2 * hits + errors)  # half of this class's F1
    if not math.isclose(metrics["macro_f1"], macro_f1):
        raise RecordRejected("inconsistent_macro_f1")


def _metrics(task_id: str, raw: Any) -> dict[str, float]:
    if not isinstance(raw, dict) or not raw:
        raise RecordRejected("missing_metrics")
    rules = TASK_METRICS[task_id]
    names = set(raw)
    if not rules["required"] <= names:
        raise RecordRejected("missing_required_metric")
    if not names <= rules["allowed"]:
        raise RecordRejected("metric_not_valid_for_task")
    metrics: dict[str, float] = {}
    for name, value in raw.items():
        if (
            isinstance(value, bool)
            or not isinstance(value, int | float)
            or abs(value) > 1e308
            or not math.isfinite(value)
        ):
            raise RecordRejected("non_finite_metric")
        metrics[name] = float(value)
    for base in {n.removesuffix("_lower").removesuffix("_upper") for n in names}:
        lo, hi = metrics.get(f"{base}_lower"), metrics.get(f"{base}_upper")
        if (lo is None) != (hi is None):
            raise RecordRejected("incomplete_interval")
        if lo is not None and hi is not None:
            if base not in metrics or not lo <= metrics[base] <= hi:
                raise RecordRejected("inconsistent_interval")
    if task_id == "UIPRMD_M07_BINARY" and any(
        not 0.0 <= v <= 1.0 for k, v in metrics.items() if k not in MATRIX
    ):
        raise RecordRejected("metric_out_of_range")
    if task_id == "KIMORE_CTS_REGRESSION" and any(
        metrics[n] < 0 for n in metrics if n.startswith(("mae", "rmse"))
    ):
        raise RecordRejected("metric_out_of_range")
    return metrics


class BenchmarkRepository:
    """Loads and validates the allowlisted evidence on each call (small, bounded files)."""

    def __init__(self, evidence_root: Path = DEFAULT_EVIDENCE_ROOT) -> None:
        self.root = Path(evidence_root)

    def _root(self) -> Path:
        if self.root.is_symlink() or self.root.is_junction() or not self.root.is_dir():
            raise EvidenceUnavailableError("evidence root unavailable")
        return self.root.resolve()

    def _index(self, root: Path) -> list[str]:
        try:
            raw = _read_json(root, *INDEX_FILE)
        except RecordRejected as exc:
            raise EvidenceUnavailableError(f"index {exc.reason}") from exc
        runs = raw.get("runs") if isinstance(raw, dict) else None
        if not isinstance(runs, list) or len(runs) > MAX_RUNS or not all(isinstance(r, str) for r in runs):
            raise EvidenceUnavailableError("index malformed")
        return runs

    def _registry(self, root: Path) -> dict[str, dict]:
        try:
            raw = _read_json(root, *REGISTRY_FILE)
        except RecordRejected as exc:
            raise EvidenceUnavailableError(f"registry {exc.reason}") from exc
        records = raw.get("records") if isinstance(raw, dict) else None
        if not isinstance(records, list):
            raise EvidenceUnavailableError("registry malformed")
        registry = {}
        for entry in records:
            if not isinstance(entry, dict):
                raise EvidenceUnavailableError("registry malformed")
            pid = entry.get("permission_id")
            if (
                not isinstance(pid, str)
                or not pid.strip()
                or pid in registry
                or entry.get("status") not in ("GRANTED", "PENDING", "DENIED", "REVOKED")
                or entry.get("dataset") not in TASK_DATASET.values()
            ):
                raise EvidenceUnavailableError("registry ambiguous")
            registry[pid] = entry
        return registry

    def _load(self, root: Path, folder: str, registry: dict[str, dict]) -> PublishedRun:
        if not SAFE_NAME.fullmatch(folder) or ".." in folder:
            raise RecordRejected("unsafe_folder_name")
        if folder.split("__", 1)[0] == "p2" or folder == "p2":
            raise RecordRejected("reserved_folder")
        manifest = _read_json(root, folder, "manifest.json")
        evidence = _read_json(root, folder, "evidence.json")
        if not isinstance(manifest, dict) or not isinstance(evidence, dict):
            raise RecordRejected("malformed_record")

        run_id = _str(manifest, "run_id")
        if not SAFE_RUN_ID.fullmatch(run_id) or ".." in run_id or run_id.replace("/", "__") != folder:
            raise RecordRejected("run_id_folder_mismatch")
        if manifest.get("status") != "COMPLETED":
            raise RecordRejected("not_completed")
        if manifest.get("is_synthetic") is not False:
            raise RecordRejected("synthetic_or_unflagged")
        task_id = _str(manifest, "task_id")
        if task_id not in TASK_DATASET:
            raise RecordRejected("task_not_served")
        dataset = _str(manifest, "dataset")
        if TASK_DATASET[task_id] != dataset:
            raise RecordRejected("task_dataset_mismatch")
        permission = registry.get(_str(manifest, "permission_id"))
        if not permission or permission.get("status") != "GRANTED" or permission.get("dataset") != dataset:
            raise RecordRejected("permission_not_granted")
        commit = _str(manifest, "commit")
        if not COMMIT.fullmatch(commit):
            raise RecordRejected("invalid_commit")
        seed = manifest.get("seed")
        if isinstance(seed, bool) or not isinstance(seed, int):
            raise RecordRejected("invalid_seed")
        split_id = _str(manifest, "split_id")
        if evidence.get("split_id") != split_id or evidence.get("task_id") != task_id:
            raise RecordRejected("evidence_manifest_mismatch")
        limitations = manifest.get("limitations")
        if (
            not isinstance(limitations, list)
            or not limitations
            or len(limitations) > 3
            or not all(isinstance(x, str) and x.strip() for x in limitations)
        ):
            raise RecordRejected("missing_limitations")
        cov = evidence.get("coverage")
        if not isinstance(cov, dict):
            raise RecordRejected("missing_coverage")
        coverage = Coverage(
            _positive_int(cov, "n_recordings"),
            _positive_int(cov, "n_subjects"),
            _positive_int(cov, "n_folds"),
        )
        if coverage.n_subjects > coverage.n_recordings or coverage.n_folds > coverage.n_subjects:
            raise RecordRejected("inconsistent_coverage")
        metrics = _metrics(task_id, manifest.get("metrics"))
        if MATRIX.intersection(metrics):
            if (
                not MATRIX <= metrics.keys()
                or any(metrics[k] < 0 or not metrics[k].is_integer() for k in MATRIX)
                or sum(metrics[k] for k in MATRIX) != coverage.n_recordings
            ):
                raise RecordRejected("invalid_confusion")
            _check_pooled_scores(metrics)
        expected = "regmetrics-v1" if dataset == "KIMORE" else "clsmetrics-v1"
        digest = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
        if (
            evidence.get("publish_version") != "publish-v2"
            or evidence.get("evaluation_version") != expected
            or evidence.get("manifest_sha256") != digest
        ):
            raise RecordRejected("invalid_evidence_version_or_digest")
        allowed = (
            {"ridge", "train_fold_mean", "cnn1d"}
            if dataset == "KIMORE"
            else {"logreg", "majority_class", "cnn1d"}
        )
        version = _str(manifest, "dataset_version")
        if (
            _str(manifest, "model") not in allowed
            or not SAFE_NAME.fullmatch(version)
            or not SAFE_NAME.fullmatch(split_id)
            or version.lower() in ("unverified", "unknown")
        ):
            raise RecordRejected("invalid_metadata")
        # Only the publisher's fixed text is public. Never echo arbitrary notes.
        approved = {
            "Research benchmark on a public dataset; not a clinical assessment, diagnosis or webcam result.",
            "Intervals: subject-cluster bootstrap over fixed out-of-fold predictions; "
            "retraining variability not included.",
            f"Dataset version: {version}; format verified as recorded in DATA_ACCESS_AND_PROVENANCE.md.",
        }
        if not set(limitations) <= approved:
            raise RecordRejected("unsafe_limitations")
        fingerprint = _str(evidence, "dataset_fingerprint")
        split_hash = _str(evidence, "split_hash")
        # Respect narrower grants even when a folder remains on the allowlist.
        scope = {"dataset_fingerprint": fingerprint, "split_hash": split_hash, "commit": commit}
        if any(k in permission and permission[k] != value for k, value in scope.items()):
            raise RecordRejected("permission_scope_mismatch")
        if "run_ids" in permission:
            ids = permission["run_ids"]
            if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids) or run_id not in ids:
                raise RecordRejected("run_not_granted")
        if not all(re.fullmatch("[a-f0-9]{64}", h) for h in (fingerprint, split_hash)):
            raise RecordRejected("invalid_data_identity")
        if any(
            re.search(r"(?i)(kimore|uiprmd)-[a-f0-9]{12}|m07_s[0-9]{2}", field)
            for field in (version, split_id, run_id)
        ):
            raise RecordRejected("private_identifier")
        return PublishedRun(
            folder=folder,
            dataset_fingerprint=fingerprint,
            split_hash=split_hash,
            run_id=run_id,
            task_id=task_id,
            dataset=dataset,
            dataset_version=_str(manifest, "dataset_version"),
            split_id=split_id,
            model=_str(manifest, "model"),
            commit=commit,
            seed=seed,
            status="COMPLETED",
            metrics=metrics,
            coverage=coverage,
            limitations=tuple(limitations),
        )

    def list_runs(self) -> list[PublishedRun]:
        root = self._root()
        folders = self._index(root)
        registry = self._registry(root)
        loaded: list[PublishedRun] = []
        for position, folder in enumerate(folders):
            try:
                loaded.append(self._load(root, folder, registry))
            except RecordRejected as exc:
                logger.warning(
                    "benchmark_record_rejected", extra={"position": position, "reason": exc.reason}
                )
        counts: dict[str, int] = {}
        for run in loaded:
            counts[run.run_id] = counts.get(run.run_id, 0) + 1
        for n in counts.values():
            if n > 1:
                logger.warning("benchmark_record_rejected", extra={"reason": "duplicate_run_id", "count": n})
        unique = [r for r in loaded if counts[r.run_id] == 1]
        groups = {}
        for run in unique:
            key = (run.task_id, run.dataset_version, run.split_id)
            identity = (run.dataset_fingerprint, run.split_hash, run.coverage)
            if groups.setdefault(key, identity) != identity:
                raise EvidenceUnavailableError("inconsistent comparison population")
        return sorted(unique, key=lambda r: (r.task_id, r.run_id))

    def get_run(self, run_id: str) -> PublishedRun | None:
        for run in self.list_runs():
            if run.run_id == run_id:
                return run
        return None
