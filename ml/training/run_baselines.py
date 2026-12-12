"""Baseline fold runner (P2, ``runner-v1``).

Run from ``ml/``::

    python training/run_baselines.py --task uiprmd --permission-id <ID from provenance record>
    python training/run_baselines.py --task synthetic        # development-only smoke run

Options: ``--data-root``, ``--split-manifest`` (default
``<data-root>/splits/<split_id>.json``, created by ``scripts/p2_dataset.py
make-folds``), ``--models``, ``--seed`` (model seed), ``--artifact-root``
(default ``ml/artifacts``), ``--config``, ``--run-id``.

For every outer fold and model: training rows are the recordings outside the
fold's test subjects; models, scalers and tuning see training rows only; the
held-out recordings get one prediction each. Per-recording predictions (with
true targets) are written under the ignored artifact root only. A run is
``COMPLETED`` only if every fold of every model finished with full, finite
coverage; otherwise it is ``FAILED``. No metrics are computed here.

Exit codes: 0 completed, 2 dataset unavailable, 4 split missing/invalid,
5 refused (permission not established), 6 run failed.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import subprocess
import sys
import traceback
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

ML_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ML_ROOT))

import numpy as np

from common.data_workspace import data_root
from common.manifest import RunManifest
from common.splits import build_split_manifest, validate_split_manifest
from datasets.base import DatasetUnavailableError, LabelKind
from datasets.registry import get_task, load_and_validate, load_config
from features import movement
from models import baselines, feature_models
from preprocessing import transforms

VERSION = "runner-v1"
DEFAULT_CONFIG = ML_ROOT / "configs" / "baselines_v1.json"
DEFAULT_ARTIFACTS = ML_ROOT / "artifacts"
EXIT_OK, EXIT_UNAVAILABLE, EXIT_SPLIT, EXIT_REFUSED, EXIT_FAILED = 0, 2, 4, 5, 6
REGRESSION_MODELS = {"train_fold_mean", "ridge"}
CLASSIFICATION_MODELS = {"majority_class", "logreg"}


class RunError(RuntimeError):
    pass


def _git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], cwd=ML_ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def code_identity() -> dict:
    """Commit plus a fingerprint of ml/ sources, so uncommitted code is detectable."""
    digest = hashlib.sha256()
    for path in sorted(ML_ROOT.rglob("*.py")):
        if any(part in {".venv", "data", "artifacts"} for part in path.relative_to(ML_ROOT).parts):
            continue
        digest.update(path.relative_to(ML_ROOT).as_posix().encode())
        digest.update(path.read_bytes())
    commit = _git("rev-parse", "HEAD") or "unknown"
    dirty = bool(_git("status", "--porcelain", "--", "."))
    return {"commit": commit, "dirty": dirty, "ml_source_sha256": digest.hexdigest()}


def _fit_predict(model: str, x_tr, y_tr, g_tr, x_te, seed: int):
    if model == "train_fold_mean":
        return baselines.TrainMeanRegressor().fit(y_tr).predict(len(x_te)), None
    if model == "majority_class":
        return baselines.MajorityClassifier().fit(y_tr.astype(int).tolist()).predict(len(x_te)), None
    if model == "ridge":
        fitted, record = feature_models.fit_ridge(x_tr, y_tr, g_tr)
        return fitted.predict(x_te), record
    if model == "logreg":
        fitted, record = feature_models.fit_logreg(x_tr, y_tr.astype(int), g_tr, seed=seed)
        return fitted.predict(x_te), record
    raise RunError(f"unknown model {model!r}")


def _check_predictions(model: str, preds: np.ndarray, n: int, labels: set[int] | None) -> np.ndarray:
    preds = np.asarray(preds)
    if preds.shape != (n,):
        raise RunError(f"{model}: expected {n} predictions, got shape {preds.shape}")
    if not np.isfinite(preds.astype(np.float64)).all():
        raise RunError(f"{model}: non-finite predictions")
    if labels is not None and not set(np.unique(preds).astype(int).tolist()) <= labels:
        raise RunError(f"{model}: predicted label outside the label set")
    return preds


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def run(args: argparse.Namespace) -> int:
    dataset_config = load_config(Path(args.dataset_config) if args.dataset_config else None)
    runner_config = json.loads(Path(args.config or DEFAULT_CONFIG).read_text(encoding="utf-8"))[args.task]
    task = get_task(args.task, dataset_config)
    root = data_root(args.data_root)
    models = args.models or runner_config["models"]
    seed = args.seed if args.seed is not None else int(runner_config["model_seed"])

    is_synthetic_task = args.task == "synthetic"
    if not is_synthetic_task and (not args.permission_id or args.permission_id.lower() == "pending"):
        print(
            "refused: real runs need --permission-id from the provenance record (not 'pending')",
            file=sys.stderr,
        )
        return EXIT_REFUSED

    try:
        result = load_and_validate(task, root)
    except DatasetUnavailableError as exc:
        print(f"unavailable: {exc}", file=sys.stderr)
        return EXIT_UNAVAILABLE
    if not result.accepted:
        print("unavailable: no eligible recordings", file=sys.stderr)
        return EXIT_UNAVAILABLE

    records = [(r.recording_key, r.subject_key, r.label) for r in result.accepted]
    split_cfg = task.settings["split"]
    split_path = (
        Path(args.split_manifest)
        if args.split_manifest
        else root / "splits" / f"{split_cfg['split_id']}.json"
    )
    split_note = "frozen manifest"
    if split_path.exists():
        manifest = json.loads(split_path.read_text(encoding="utf-8"))
    elif is_synthetic_task:
        manifest = build_split_manifest(
            records,
            split_id=split_cfg["split_id"],
            dataset=result.spec.dataset,
            dataset_fingerprint=result.fingerprint,
            n_folds=int(split_cfg["n_folds"]),
            seed=int(split_cfg["seed"]),
        )
        split_note = "built in memory (synthetic smoke only)"
    else:
        print(
            f"split missing: run scripts/p2_dataset.py make-folds --dataset {args.task} first",
            file=sys.stderr,
        )
        return EXIT_SPLIT
    required = set(task.spec.label_mapping) if task.spec.label_mapping else None
    try:
        validate_split_manifest(
            manifest,
            records,
            dataset_fingerprint=result.fingerprint,
            expected_folds=int(split_cfg["n_folds"]),
            required_classes=required,
        )
    except ValueError as exc:
        print(f"split invalid: {exc}", file=sys.stderr)
        return EXIT_SPLIT

    is_regression = task.spec.label_kind is LabelKind.CTS
    allowed = REGRESSION_MODELS if is_regression else CLASSIFICATION_MODELS
    if not set(models) <= allowed:
        print(f"refused: models {sorted(set(models) - allowed)} do not belong to this task", file=sys.stderr)
        return EXIT_REFUSED

    started = datetime.now(UTC)
    run_id = (
        args.run_id
        or f"{task.settings['task_id'].lower()}__{manifest['split_id']}__s{seed}__{started:%Y%m%dT%H%M%SZ}"
    )
    run_dir = Path(args.artifact_root or DEFAULT_ARTIFACTS) / run_id
    if run_dir.exists():
        print(f"refused: run directory already exists ({run_id}); run ids are immutable", file=sys.stderr)
        return EXIT_REFUSED

    keys = [r.recording_key for r in result.accepted]
    index = {k: i for i, k in enumerate(keys)}
    y = np.asarray([r.label for r in result.accepted], dtype=np.float64)
    groups = np.asarray([r.subject_key for r in result.accepted])
    needs_features = any(m in {"ridge", "logreg"} for m in models)
    schema = movement.schema_for(result.spec.dataset) if needs_features else None
    x = movement.feature_matrix(result.accepted, schema) if schema else np.zeros((len(keys), 0))
    labels = set(task.spec.label_mapping) if task.spec.label_mapping else None
    identity = code_identity()

    run_config = {
        "runner": VERSION,
        "run_id": run_id,
        "task_id": task.settings["task_id"],
        "dataset": result.spec.dataset,
        "dataset_version": result.accepted[0].dataset_version,
        "dataset_fingerprint": result.fingerprint,
        "inclusion": result.spec.as_dict(),
        "split_id": manifest["split_id"],
        "split_hash": manifest["split_hash"],
        "split_source": split_note,
        "models": models,
        "model_seed": seed,
        "versions": {
            "preprocessing": transforms.VERSION,
            "features": movement.VERSION if schema else None,
            "baselines": baselines.VERSION,
            "feature_models": feature_models.VERSION,
        },
        "feature_schema": schema.describe() if schema else None,
        "model_inputs": {
            m: (
                "none (training labels only)"
                if m in {"train_fold_mean", "majority_class"}
                else "feat-v1 vector"
            )
            for m in models
        },
        "code": identity,
        "environment": {"python": platform.python_version(), "numpy": np.__version__},
        "command": sys.argv,
        "started_utc": started.isoformat(),
        "is_synthetic": result.is_synthetic,
    }
    _write_json(run_dir / "run_config.json", run_config)

    exit_code = EXIT_OK
    log_lines = [f"{run_id} started {started.isoformat()} split={manifest['split_id']} ({split_note})"]
    for model in models:
        rows, tuning, status, error = [], {}, "COMPLETED", None
        covered = np.zeros(len(keys), dtype=int)
        try:
            for fold, spec in sorted(manifest["folds"].items()):
                test_idx = np.asarray(sorted(index[k] for k in spec["test_recordings"]))
                train_mask = np.ones(len(keys), dtype=bool)
                train_mask[test_idx] = False
                if set(groups[train_mask]) & set(groups[test_idx]):
                    raise RunError(f"{fold}: subject leakage between train and test")
                preds, record = _fit_predict(
                    model, x[train_mask], y[train_mask], groups[train_mask], x[test_idx], seed
                )
                preds = _check_predictions(model, preds, len(test_idx), None if is_regression else labels)
                covered[test_idx] += 1
                if record is not None:
                    tuning[fold] = {k: v for k, v in asdict(record).items() if k != "inner_partitions"}
                for i, p in zip(test_idx, preds, strict=True):
                    rows.append(
                        {
                            "recording_key": keys[i],
                            "subject_key": groups[i],
                            "fold": fold,
                            "model": model,
                            "y_true": y[i] if is_regression else int(y[i]),
                            "y_pred": float(p) if is_regression else int(p),
                        }
                    )
                log_lines.append(f"{model} {fold}: train={int(train_mask.sum())} test={len(test_idx)} ok")
            if not np.all(covered == 1):
                raise RunError(f"{model}: coverage incomplete ({int((covered == 1).sum())}/{len(keys)})")
        except Exception as exc:  # noqa: BLE001 - any failure is recorded as FAILED, never partial
            status, error = "FAILED", f"{type(exc).__name__}: {exc}"
            log_lines.append(f"{model} FAILED: {error}")
            log_lines.append(traceback.format_exc())
            exit_code = EXIT_FAILED

        model_dir = run_dir / model
        limitations = [
            "Out-of-fold predictions only; metrics are computed and published separately (Phase 04).",
            f"Dataset format source: {result.accepted[0].layout.source}.",
        ]
        if result.is_synthetic:
            limitations.insert(0, "SYNTHETIC development data: software smoke test, not a benchmark result.")
        manifest_obj = RunManifest.from_dict(
            {
                "run_id": f"{run_id}/{model}",
                "task_id": task.settings["task_id"],
                "dataset": result.spec.dataset,
                "dataset_version": run_config["dataset_version"],
                "permission_id": "synthetic-dev" if result.is_synthetic else args.permission_id,
                "split_id": manifest["split_id"],
                "model": model,
                "commit": identity["commit"] + ("-dirty" if identity["dirty"] else ""),
                "seed": seed,
                "status": status,
                "is_synthetic": result.is_synthetic,
                "limitations": limitations,
            }
        )
        payload = asdict(manifest_obj)
        payload.update({"error": error, "predictions": len(rows) if status == "COMPLETED" else 0})
        _write_json(model_dir / "manifest.json", payload)
        if tuning:
            _write_json(model_dir / "tuning.json", tuning)
        if status == "COMPLETED":
            with (model_dir / "predictions.csv").open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        print(f"{model}: {status} predictions={payload['predictions']}/{len(keys)}")

    (run_dir / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    if result.is_synthetic:
        print("NOTE: synthetic development run; not a benchmark result", file=sys.stderr)
    print(f"run directory: {run_dir} (local only; contains per-recording predictions)")
    return exit_code


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="run_baselines", description="Run baseline models over frozen outer folds"
    )
    p.add_argument("--task", required=True, choices=("kimore", "uiprmd", "synthetic"))
    p.add_argument("--data-root", help="dataset root (overrides REHAVERSE_ML_DATA_ROOT and ml/data)")
    p.add_argument("--split-manifest", help="frozen split manifest JSON")
    p.add_argument("--models", nargs="+", help="subset of the configured models")
    p.add_argument("--seed", type=int, help="model seed (default from config)")
    p.add_argument("--artifact-root", help="run output root (default ml/artifacts, git-ignored)")
    p.add_argument("--config", help="runner config (default configs/baselines_v1.json)")
    p.add_argument("--dataset-config", help="dataset config (default configs/datasets_v1.json)")
    p.add_argument("--permission-id", help="permission/licence record id; required for real data")
    p.add_argument("--run-id", help="explicit run id (must not already exist)")
    return p


def main(argv: list[str] | None = None) -> int:
    return run(build_parser().parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
