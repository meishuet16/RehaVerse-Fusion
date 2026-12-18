"""Aggregate evidence publication and validation (``publish-v2``). Fail-closed.

A comparison is **eligible** for ``docs/experiments/`` only if:

* every run is ``COMPLETED`` and the prediction sets are matched (``predictions.py``);
* it is not synthetic;
* every manifest's ``permission_id`` appears in
  ``docs/experiments/p2/permissions.json`` with status ``GRANTED`` for the same
  dataset;
* every run has a recorded code identity (commit, dirty flag, source hash).
  A dirty tree is published as such, never hidden.

Each model gets ``docs/experiments/<run_id with '/' -> '__'>/`` containing:

* ``manifest.json``: validated by ``common.manifest.RunManifest``, with metrics;
* ``metrics.csv``, ``test-output.txt``, ``limitations.md``;
* ``run_config.sanitized.json``: no absolute paths or command arguments;
* ``evidence.json``: coverage, non-suppressed fold aggregates, paired differences
  and findings.

Before anything is written, the bundle is scanned for every subject key,
recording key and absolute path. Any hit aborts publication. Existing folders
are never overwritten with different content.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from common.manifest import ManifestError, RunManifest
from evaluation.predictions import MatchedPredictions

VERSION = "publish-v2"
REQUIRED_FILES = (
    "manifest.json",
    "metrics.csv",
    "test-output.txt",
    "limitations.md",
    "run_config.sanitized.json",
    "evidence.json",
)
ABS_PATH = re.compile(r"((?<![A-Za-z])[A-Za-z]:[\\/])|(/home/)|(/Users/)|(\\\\)")
SANITIZED_DROP = {"command", "run_id"}


class PublicationError(ValueError):
    pass


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise PublicationError("duplicate permission field")
    return obj


def load_registry(path: Path) -> dict[str, dict]:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_unique_fields)
        records = raw["records"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        raise PublicationError("permission registry missing or malformed") from exc
    if not isinstance(records, list):
        raise PublicationError("invalid permission records")
    grants = {}
    for r in records:
        if (
            not isinstance(r, dict)
            or not isinstance(r.get("permission_id"), str)
            or not r["permission_id"]
            or r["permission_id"] in grants
        ):
            raise PublicationError("ambiguous permission")
        grants[r["permission_id"]] = r
    return grants


def eligibility(matched: MatchedPredictions, registry: dict[str, dict]) -> list[str]:
    reasons = []
    if matched.is_synthetic:
        reasons.append("synthetic development data is never published as evidence")
    for model, s in matched.sets.items():
        pid = s.manifest.get("permission_id")
        record = registry.get(pid)
        if not record or record.get("status") != "GRANTED" or record.get("dataset") != matched.dataset:
            reasons.append(
                f"{model}: permission_id {pid!r} is not GRANTED for {matched.dataset} in the registry"
            )
        elif any(
            key in record and record[key] != expected
            for key, expected in {
                "dataset_fingerprint": matched.dataset_fingerprint,
                "split_hash": matched.split_hash,
                "commit": s.manifest.get("commit"),
            }.items()
        ):
            reasons.append(f"{model}: permission scope mismatch")
        elif "run_ids" in record:
            ids = record["run_ids"]
            if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids) or s.run_id not in ids:
                reasons.append(f"{model}: run not granted")
        code = s.run_config.get("code") or {}
        if not code.get("commit") or "dirty" not in code or not code.get("ml_source_sha256"):
            reasons.append(f"{model}: run has no recorded code identity")
    return reasons


def _flat_metrics(model_report: dict, regression: bool) -> dict[str, float]:
    out: dict[str, float] = {}

    def add(prefix: str, ci: dict) -> None:
        for key in ("estimate", "lower", "upper"):
            if ci.get(key) is not None:
                out[f"{prefix}_{key}" if key != "estimate" else prefix] = float(ci[key])

    if regression:
        add("mae", model_report["mae_recording_weighted"])
        add("rmse", model_report["rmse"])
        out["mean_signed_error"] = float(model_report["mean_signed_error"])
        if model_report.get("mae_subject_weighted") is not None:
            out["mae_subject_weighted"] = float(model_report["mae_subject_weighted"])
    else:
        add("macro_f1", model_report["macro_f1"])
        for i, row in enumerate(model_report["confusion_matrix"]["counts"]):
            for j, count in enumerate(row):
                out[f"confusion_{i}{j}"] = count
        for name, ci in model_report["recall"].items():
            add(f"recall_{name}", ci)
    return out


def _sanitize(config: dict) -> dict:
    clean = {k: v for k, v in config.items() if k not in SANITIZED_DROP}
    text = json.dumps(clean, sort_keys=True, default=str)
    if ABS_PATH.search(text):
        raise PublicationError("run config still contains an absolute path after sanitising")
    return clean


def build_bundle(matched: MatchedPredictions, report: dict, eval_command: str, test_summary: str) -> dict:
    """Return ``{folder_name: {file_name: text}}``. Nothing is written here."""
    regression = matched.is_regression
    published = datetime.now(UTC).replace(microsecond=0).isoformat()
    bundles: dict[str, dict[str, str]] = {}
    for model, s in matched.sets.items():
        model_report = report["models"][model]
        metrics = _flat_metrics(model_report, regression)
        code = s.run_config["code"]
        limitations = [
            "Research benchmark on a public dataset; not a clinical assessment, diagnosis or webcam result.",
            "Intervals: subject-cluster bootstrap over fixed out-of-fold predictions; retraining variability not included.",
            f"Dataset version: {matched.dataset_version}; format verified as recorded in DATA_ACCESS_AND_PROVENANCE.md.",
        ]
        if code.get("dirty"):
            limitations.append(f"Run executed from a dirty tree; ml/ source hash {code['ml_source_sha256']}.")
        if matched.is_synthetic:
            limitations.insert(0, "SYNTHETIC development data: dry run only, not evidence.")
        manifest = RunManifest.from_dict(
            {
                **{
                    k: s.manifest[k]
                    for k in ("run_id", "task_id", "dataset", "dataset_version", "split_id", "model")
                },
                "permission_id": s.manifest["permission_id"],
                "commit": s.manifest["commit"],
                "seed": int(s.manifest["seed"]),
                "status": "COMPLETED",
                "is_synthetic": bool(s.manifest["is_synthetic"]),
                "metrics": metrics,
                "limitations": limitations,
            }
        )
        metrics_csv = io.StringIO()
        writer = csv.writer(metrics_csv, lineterminator="\n")
        writer.writerow(["metric", "value", "n_boot", "seed"])
        for name, value in metrics.items():
            writer.writerow([name, repr(value), report["bootstrap"]["n_boot"], report["bootstrap"]["seed"]])
        evidence = {
            "publish_version": VERSION,
            "manifest_sha256": hashlib.sha256(
                json.dumps(manifest.__dict__, sort_keys=True).encode()
            ).hexdigest(),
            "evaluation_version": report["version"],
            "published_utc": published,
            "task_id": matched.task_id,
            "primary_estimand": report["primary_estimand"],
            "dataset_fingerprint": matched.dataset_fingerprint,
            "split_id": matched.split_id,
            "split_hash": matched.split_hash,
            "compared_models": matched.models,
            "coverage": report["coverage"],
            "bootstrap": report["bootstrap"],
            "model": {k: v for k, v in model_report.items()},
            "paired_differences": report.get("paired_mae_differences")
            or report.get("paired_macro_f1_differences"),
            "error_analysis": report["error_analysis"],
            "findings": report["findings"],
            "code": code,
        }
        test_output = "\n".join(
            [
                f"evaluation command: {eval_command}",
                "comparability: PASSED (same task, dataset fingerprint, split hash, recordings, folds, targets)",
                (
                    f"coverage: {report['coverage']['n_recordings']} recordings, "
                    f"{report['coverage']['n_subjects']} subjects, {report['coverage']['n_folds']} folds"
                ),
                f"tests: {test_summary}",
            ]
        )
        bundles[s.manifest["run_id"].replace("/", "__")] = {
            "manifest.json": json.dumps(manifest.__dict__, indent=2, sort_keys=True) + "\n",
            "metrics.csv": metrics_csv.getvalue(),
            "test-output.txt": test_output + "\n",
            "limitations.md": "# Limitations\n\n" + "\n".join(f"- {x}" for x in limitations) + "\n",
            "run_config.sanitized.json": json.dumps(_sanitize(s.run_config), indent=2, sort_keys=True) + "\n",
            "evidence.json": json.dumps(evidence, indent=2, sort_keys=True, default=str) + "\n",
        }
    _scan(bundles, matched)
    return bundles


def _scan(bundles: dict, matched: MatchedPredictions) -> None:
    tokens = set(matched.keys) | set(matched.subjects.tolist())
    for folder, files in bundles.items():
        for name, text in files.items():
            if ABS_PATH.search(text):
                raise PublicationError(f"{folder}/{name}: absolute path found; not published")
            for token in tokens:
                if re.search(rf"(?<![\w-]){re.escape(token)}(?![\w-])", text):
                    raise PublicationError(
                        f"{folder}/{name}: contains a recording or subject key; not published"
                    )


def write_bundle(bundles: dict, root: Path) -> list[Path]:
    written = []
    for folder, files in bundles.items():
        if (
            not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,199}", folder)
            or ".." in folder
            or set(files) != set(REQUIRED_FILES)
        ):
            raise PublicationError("invalid evidence bundle path")
        target = root / folder
        if target.is_symlink() or target.is_junction():
            raise PublicationError("invalid evidence folder")
        if target.exists():
            existing = {p.name: p.read_text(encoding="utf-8") for p in target.iterdir() if p.is_file()}
            stable = {k: v for k, v in files.items() if k not in {"evidence.json"}}
            if any(existing.get(k) != v for k, v in stable.items()):
                raise PublicationError(f"{folder} already published with different content; use a new run")
            continue
        target.mkdir(parents=True)
        for name, text in files.items():
            (target / name).write_text(text, encoding="utf-8", newline="\n")
        written.append(target)
    return written


def validate_published(root: Path) -> dict[str, list[str]]:
    """Check every ``<root>/*/manifest.json`` folder. Returns ``{folder: [errors]}``."""
    results: dict[str, list[str]] = {}
    for manifest_path in sorted(Path(root).glob("*/manifest.json")):
        folder = manifest_path.parent
        errors: list[str] = []
        missing = [f for f in REQUIRED_FILES if not (folder / f).is_file()]
        if missing:
            errors.append(f"missing files {missing}")
        try:
            raw = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest = RunManifest.from_dict(raw)
            if manifest.status != "COMPLETED" or not manifest.metrics:
                errors.append("published runs must be COMPLETED with metrics")
            if manifest.is_synthetic:
                errors.append("synthetic run in published evidence")
            if any(not math.isfinite(v) for v in manifest.metrics.values()):
                errors.append("non-finite metric")
            if (folder / "metrics.csv").is_file():
                with (folder / "metrics.csv").open(encoding="utf-8") as handle:
                    rows = {r["metric"]: float(r["value"]) for r in csv.DictReader(handle)}
                if rows != manifest.metrics:
                    errors.append("metrics.csv does not match manifest metrics")
        except (json.JSONDecodeError, ManifestError, KeyError, TypeError, ValueError) as exc:
            errors.append(f"invalid manifest or metrics: {type(exc).__name__}: {exc}")
        for path in folder.iterdir():
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            if ABS_PATH.search(text):
                errors.append(f"{path.name}: absolute path")
            if path.suffix == ".json":
                try:
                    json.loads(text)
                except json.JSONDecodeError:
                    errors.append(f"{path.name}: malformed JSON")
        results[folder.name] = errors
    return results
