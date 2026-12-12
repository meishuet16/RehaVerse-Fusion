"""Shared run inputs for the baseline and CNN runners (same population, same folds).

``load_inputs`` enforces, in order: permission for real data, dataset
availability, eligible recordings, a frozen split manifest (built in memory
only for synthetic smoke runs), and split validation against the current
dataset fingerprint. It returns an exit code instead of raising, so both CLIs
report the same failures the same way.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from common.data_workspace import data_root
from common.splits import build_split_manifest, validate_split_manifest
from datasets.base import DatasetUnavailableError
from datasets.registry import DatasetTask, get_task, load_and_validate, load_config
from datasets.validation import ValidationResult

ML_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ARTIFACTS = ML_ROOT / "artifacts"
EXIT_OK, EXIT_UNAVAILABLE, EXIT_SPLIT, EXIT_REFUSED, EXIT_FAILED = 0, 2, 4, 5, 6


@dataclass
class RunInputs:
    task: DatasetTask
    root: Path
    result: ValidationResult
    manifest: dict
    records: list[tuple]
    split_note: str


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


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def training_grant(root: Path, dataset: str, permission_id: str | None) -> dict | None:
    """Local use is independent of the aggregate publication registry."""
    if not permission_id or permission_id.lower() == "pending":
        return None
    try:
        grants = json.loads((root / "training_permissions.json").read_text(encoding="utf-8"))["records"]
        matches = [g for g in grants if g["permission_id"] == permission_id]
        if len(matches) == 1:
            g = matches[0]
            if (
                g["dataset"] == dataset
                and g["status"] == "GRANTED"
                and g["schema_verified"] is True
                and g["evidence"]
                and g["dataset_version"] not in ("", "unverified")
                and g["dataset_fingerprint"]
            ):
                return g
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def load_inputs(
    task_name: str,
    data_root_arg: str | None,
    dataset_config_arg: str | None,
    split_manifest_arg: str | None,
    permission_id: str | None,
) -> RunInputs | int:
    task = get_task(task_name, load_config(Path(dataset_config_arg) if dataset_config_arg else None))
    root = data_root(data_root_arg)
    is_synthetic_task = task_name in ("synthetic", "synthetic_regression")
    grant = None if is_synthetic_task else training_grant(root, task.spec.dataset, permission_id)
    if not is_synthetic_task and not grant:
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

    if grant and (
        result.is_synthetic
        or grant["dataset_fingerprint"] != result.fingerprint
        or any(r.dataset_version != grant["dataset_version"] for r in result.accepted)
    ):
        print("refused: dataset does not match training grant", file=sys.stderr)
        return EXIT_REFUSED
    records = [(r.recording_key, r.subject_key, r.label) for r in result.accepted]
    split_cfg = task.settings["split"]
    split_path = (
        Path(split_manifest_arg) if split_manifest_arg else root / "splits" / f"{split_cfg['split_id']}.json"
    )
    split_note = "frozen manifest"
    if split_path.exists():
        try:
            manifest = json.loads(split_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return EXIT_SPLIT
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
            f"split missing: run scripts/p2_dataset.py make-folds --dataset {task_name} first",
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
            expected_settings=split_cfg,
            expected_dataset=result.spec.dataset,
        )
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        print(f"split invalid: {exc}", file=sys.stderr)
        return EXIT_SPLIT
    return RunInputs(task, root, result, manifest, records, split_note)
