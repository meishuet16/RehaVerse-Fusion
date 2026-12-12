"""CNN fold runner (``cnn-runner-v2``): same population and frozen folds as the baselines.

Run from ``ml/`` (full research environment, PyTorch CPU)::

    python training/run_cnn.py --task uiprmd --permission-id <ID>              # all folds
    python training/run_cnn.py --task uiprmd --permission-id <ID> --folds fold0  # one fold
    python training/run_cnn.py --task uiprmd --permission-id <ID> --resume <RUN_ID>
    python training/run_cnn.py --task synthetic                                 # smoke only

Layout under the ignored artifact root::

    <run_id>/run_config.json
    <run_id>/cnn1d/<fold>/{best.pt, history.json, prep_state.json, fold_result.json, predictions.csv}
    <run_id>/cnn1d/{manifest.json, predictions.csv}   # predictions.csv only when all folds completed
    <run_id>/run.log

Each fold uses seed ``config.seed + fold number``. ``--resume`` continues an
existing run only if the dataset fingerprint, split hash, config and seed are
unchanged; folds with a completed ``fold_result.json`` are not retrained.
Status: ``COMPLETED`` (all folds, full coverage), ``RUNNING`` (some folds still
to do), or ``FAILED`` (any fold failed). No metrics are computed here.
"""

from __future__ import annotations

import argparse
import csv
import json
import platform
import sys
import traceback
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

ML_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ML_ROOT))

import numpy as np
import torch

from common.manifest import RunManifest
from datasets.base import LabelKind
from models import cnn
from preprocessing.transforms import VERSION as PREP_VERSION
from preprocessing.transforms import PreprocessConfig
from training import cnn_trainer
from training.run_common import (
    DEFAULT_ARTIFACTS,
    EXIT_FAILED,
    EXIT_OK,
    EXIT_REFUSED,
    code_identity,
    load_inputs,
    write_json,
)
from training.sequence_data import resample_all

VERSION = "cnn-runner-v2"
MODEL = "cnn1d"
DEFAULT_CONFIG = ML_ROOT / "configs" / "cnn_v2.json"


def _fold_number(fold: str) -> int:
    return int("".join(ch for ch in fold if ch.isdigit()) or 0)


def _identity_matches(previous: dict, current: dict) -> list[str]:
    keys = ("dataset_fingerprint", "split_hash", "train_config", "seed", "task_id", "source_hash")
    current = json.loads(json.dumps(current, default=str))  # same JSON form as the saved config
    return [k for k in keys if previous.get(k) != current.get(k)]


def run(args: argparse.Namespace) -> int:
    raw_config = json.loads(Path(args.config or DEFAULT_CONFIG).read_text(encoding="utf-8"))
    config = cnn_trainer.TrainConfig.from_json(raw_config)
    if args.seed is not None:
        config = cnn_trainer.TrainConfig(**{**asdict(config), "seed": args.seed})
    inputs = load_inputs(
        args.task, args.data_root, args.dataset_config, args.split_manifest, args.permission_id
    )
    if isinstance(inputs, int):
        return inputs
    task, result, manifest = inputs.task, inputs.result, inputs.manifest
    is_regression = task.spec.label_kind is LabelKind.CTS
    task_kind = "regression" if is_regression else "binary"

    folds = sorted(manifest["folds"])
    selected = args.folds or folds
    unknown = sorted(set(selected) - set(folds))
    if unknown:
        print(f"refused: unknown folds {unknown}", file=sys.stderr)
        return EXIT_REFUSED

    started = datetime.now(UTC)
    artifact_root = Path(args.artifact_root or DEFAULT_ARTIFACTS)
    identity = code_identity()
    current = {
        "runner": VERSION,
        "source_hash": identity["ml_source_sha256"],
        "exclusions": result.counts_by_reason(),
        "optimizer": "Adam",
        "loss": "MSE" if is_regression else "BCEWithLogitsLoss",
        "initialization": "PyTorch default random per fold",
        "channels": result.spec.expected_channels,
        "task_id": task.settings["task_id"],
        "dataset": result.spec.dataset,
        "dataset_version": result.accepted[0].dataset_version,
        "dataset_fingerprint": result.fingerprint,
        "split_id": manifest["split_id"],
        "split_hash": manifest["split_hash"],
        "split_source": inputs.split_note,
        "train_config": asdict(config),
        "seed": config.seed,
        "task_kind": task_kind,
        "is_synthetic": result.is_synthetic,
    }
    if args.resume:
        run_id = args.resume
        run_dir = artifact_root / run_id
        if not (run_dir / "run_config.json").exists():
            print(f"refused: no run to resume at {run_id}", file=sys.stderr)
            return EXIT_REFUSED
        previous = json.loads((run_dir / "run_config.json").read_text(encoding="utf-8"))
        mismatched = _identity_matches(previous, current)
        if mismatched:
            print(f"refused: cannot resume, changed {mismatched}; start a new run", file=sys.stderr)
            return EXIT_REFUSED
    else:
        run_id = args.run_id or (
            f"{current['task_id'].lower()}__{manifest['split_id']}__cnn_s{config.seed}__{started:%Y%m%dT%H%M%SZ}"
        )
        run_dir = artifact_root / run_id
        if run_dir.exists():
            print(f"refused: run directory already exists ({run_id}); use --resume", file=sys.stderr)
            return EXIT_REFUSED
        write_json(run_dir / "split.json", manifest)
        channels = result.spec.expected_channels
        write_json(
            run_dir / "run_config.json",
            {
                **current,
                "run_id": run_id,
                "model": MODEL,
                "architecture": cnn.CNNConfig(
                    len(channels),
                    task_kind,
                    config.target_length,
                    config.widths,
                    config.kernels,
                ).to_dict(),
                "versions": {
                    "preprocessing": PREP_VERSION,
                    "cnn": cnn.VERSION,
                    "trainer": cnn_trainer.TRAINER_VERSION,
                },
                "model_input": f"[batch, {len(channels)}, {config.target_length}] prep-v2 sequences, inner-train scaled",
                "pretrained_weights": None,
                "code": identity,
                "environment": {
                    "python": platform.python_version(),
                    "numpy": np.__version__,
                    "torch": torch.__version__,
                    "device": config.device,
                    "cpu": platform.machine(),
                    "torch_threads": torch.get_num_threads(),
                    "nondeterminism_note": "deterministic algorithms requested (warn_only); CPU only",
                },
                "command": sys.argv,
                "started_utc": started.isoformat(),
            },
        )

    keys = [r.recording_key for r in result.accepted]
    index = {k: i for i, k in enumerate(keys)}
    y = np.asarray([r.label for r in result.accepted], dtype=np.float64)
    groups = np.asarray([r.subject_key for r in result.accepted])
    prep = PreprocessConfig(
        target_length=config.target_length,
        min_frames=result.spec.min_frames,
        expected_channels=len(result.spec.expected_channels),
    )
    x_all, original_frames = resample_all(result.accepted, prep)

    model_dir = run_dir / MODEL
    log = [f"{run_id} {'resumed' if args.resume else 'started'} {started.isoformat()} folds={selected}"]
    failed = None
    for fold in selected:
        fold_dir = model_dir / fold
        if (fold_dir / "fold_result.json").exists():
            done = json.loads((fold_dir / "fold_result.json").read_text(encoding="utf-8"))
            if done.get("status") == "COMPLETED":
                log.append(f"{fold}: already completed, skipped")
                continue
        test_idx = np.asarray(sorted(index[k] for k in manifest["folds"][fold]["test_recordings"]))
        train_mask = np.ones(len(keys), dtype=bool)
        train_mask[test_idx] = False
        fold_seed = config.seed + _fold_number(fold)
        try:
            if set(groups[train_mask]) & set(groups[test_idx]):
                raise RuntimeError("subject leakage between outer train and test")
            out = cnn_trainer.train_fold(
                x_all[train_mask],
                y[train_mask],
                groups[train_mask],
                x_all[test_idx],
                task_kind,
                config,
                fold_seed,
                held_out=manifest["folds"][fold]["validation_subjects"],
                checkpoint_path=fold_dir / "best.pt",
            )
            if set(out.val_subject_keys) & set(groups[test_idx]):
                raise RuntimeError("validation subjects overlap the outer test fold")
            rows = []
            for i, p in zip(test_idx, out.test_predictions, strict=True):
                row = {"recording_key": keys[i], "subject_key": groups[i], "fold": fold, "model": MODEL}
                if is_regression:
                    row.update({"y_true": y[i], "y_pred": float(p)})
                else:
                    row.update({"y_true": int(y[i]), "y_pred": int(p > 0), "logit": float(p)})
                rows.append(row)
            with (fold_dir / "predictions.csv").open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            write_json(fold_dir / "history.json", {"history": out.history})
            write_json(fold_dir / "prep_state.json", {"preprocessing": prep.to_dict(), **out.fitted_state})
            fold_result = {
                "status": "COMPLETED",
                "fold": fold,
                "fold_seed": fold_seed,
                "best_epoch": out.best_epoch,
                "epochs_run": out.epochs_run,
                "stopped_early": out.stopped_early,
                "best_val_metric": out.best_val_metric,
                "n_parameters": out.n_parameters,
                "n_inner_train_subjects": out.n_inner_train_subjects,
                "n_val_subjects": out.n_val_subjects,
                "n_train_recordings": int(train_mask.sum()),
                "n_test_recordings": len(test_idx),
                "test_original_frames": {
                    "min": int(min(original_frames[i] for i in test_idx)),
                    "max": int(max(original_frames[i] for i in test_idx)),
                },
                "runtime_s": round(out.runtime_s, 3),
            }
            write_json(fold_dir / "fold_result.json", fold_result)
            log.append(
                f"{fold}: COMPLETED best_epoch={out.best_epoch}/{out.epochs_run} "
                f"params={out.n_parameters} runtime={out.runtime_s:.1f}s"
            )
            print(f"{fold}: COMPLETED best_epoch={out.best_epoch} epochs={out.epochs_run}")
        except Exception as exc:  # noqa: BLE001 - recorded as an explicit FAILED fold
            failed = f"{fold}: {type(exc).__name__}: {exc}"
            write_json(fold_dir / "fold_result.json", {"status": "FAILED", "fold": fold, "error": failed})
            log += [f"{fold}: FAILED {failed}", traceback.format_exc()]
            print(f"{fold}: FAILED {exc}", file=sys.stderr)
            break

    completed = [
        f
        for f in folds
        if (model_dir / f / "fold_result.json").exists()
        and json.loads((model_dir / f / "fold_result.json").read_text(encoding="utf-8"))["status"]
        == "COMPLETED"
    ]
    status, n_predictions = ("FAILED" if failed else "RUNNING"), 0
    if not failed and completed == folds:
        rows = []
        for f in folds:
            with (model_dir / f / "predictions.csv").open(encoding="utf-8") as handle:
                rows.extend(csv.DictReader(handle))
        counts = {k: 0 for k in keys}
        for row in rows:
            counts[row["recording_key"]] = counts.get(row["recording_key"], 0) + 1
        if all(c == 1 for c in counts.values()) and len(counts) == len(keys):
            status, n_predictions = "COMPLETED", len(rows)
            with (model_dir / "predictions.csv").open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        else:
            status, failed = "FAILED", "coverage check failed: each recording needs exactly one prediction"

    limitations = [
        "Out-of-fold predictions only; metrics are computed and published separately (Phase 04).",
        "Model trained from random initialisation; no pretrained weights.",
    ]
    if result.is_synthetic:
        limitations.insert(0, "SYNTHETIC development data: software smoke test, not a benchmark result.")
    manifest_obj = RunManifest.from_dict(
        {
            "run_id": f"{run_id}/{MODEL}",
            "task_id": current["task_id"],
            "dataset": result.spec.dataset,
            "dataset_version": current["dataset_version"],
            "permission_id": "synthetic-dev" if result.is_synthetic else args.permission_id,
            "split_id": manifest["split_id"],
            "model": MODEL,
            "commit": identity["commit"] + ("-dirty" if identity["dirty"] else ""),
            "seed": config.seed,
            "status": status,
            "is_synthetic": result.is_synthetic,
            "limitations": limitations,
        }
    )
    write_json(
        model_dir / "manifest.json",
        {
            **asdict(manifest_obj),
            "completed_folds": completed,
            "pending_folds": [f for f in folds if f not in completed],
            "error": failed,
            "predictions": n_predictions,
        },
    )
    with (run_dir / "run.log").open("a", encoding="utf-8") as handle:
        handle.write("\n".join(log) + "\n")
    print(
        f"{MODEL}: {status} completed_folds={len(completed)}/{len(folds)} predictions={n_predictions}/{len(keys)}"
    )
    if status == "RUNNING":
        print(f"resume with: python training/run_cnn.py --task {args.task} --resume {run_id} [same options]")
    if result.is_synthetic:
        print("NOTE: synthetic development run; not a benchmark result", file=sys.stderr)
    return EXIT_FAILED if status == "FAILED" else EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="run_cnn", description="Train the scratch 1D CNN over frozen outer folds"
    )
    p.add_argument("--task", required=True, choices=("kimore", "uiprmd", "synthetic", "synthetic_regression"))
    p.add_argument("--data-root", help="dataset root (overrides REHAVERSE_ML_DATA_ROOT and ml/data)")
    p.add_argument("--split-manifest", help="frozen split manifest JSON")
    p.add_argument("--config", help="CNN config (default configs/cnn_v2.json)")
    p.add_argument("--dataset-config", help="dataset config (default configs/datasets_v2.json)")
    p.add_argument("--artifact-root", help="run output root (default ml/artifacts, git-ignored)")
    p.add_argument("--permission-id", help="permission/licence record id; required for real data")
    p.add_argument("--seed", type=int, help="override the configured seed (recorded)")
    p.add_argument(
        "--folds", nargs="+", help="run only these folds (status stays RUNNING until all are done)"
    )
    p.add_argument("--run-id", help="explicit new run id")
    p.add_argument("--resume", help="continue an existing run id with unchanged inputs")
    return p


def main(argv: list[str] | None = None) -> int:
    return run(build_parser().parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
