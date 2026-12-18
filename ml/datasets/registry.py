"""Dataset registry: adapter + validation spec per dataset name (P2)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from datasets import kimore, synthetic, uiprmd
from datasets.base import AccessStatus, DatasetUnavailableError, LabelKind, LoadResult
from datasets.validation import ValidationResult, ValidationSpec, validate_dataset

ML_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ML_ROOT / "configs" / "datasets_v2.json"
DATASET_NAMES = ("kimore", "uiprmd", "synthetic", "synthetic_regression")


def load_config(path: Path | None = None) -> dict:
    return json.loads((path or DEFAULT_CONFIG).read_text(encoding="utf-8"))


class SyntheticAdapter:
    """Development-only in-memory dataset for exercising the CLI end to end."""

    name = synthetic.NAME
    task_id = "SYNTHETIC_DEV"

    def __init__(self, seed: int, kind: LabelKind) -> None:
        self.kind = kind
        self.seed = seed

    def load(self, root: Path) -> LoadResult:
        recs = synthetic.make_recordings(n_subjects=12, per_subject=4, seed=self.seed, label_kind=self.kind)
        return LoadResult(synthetic.NAME, "dev", recs, [])


@dataclass
class DatasetTask:
    name: str
    adapter: object
    spec: ValidationSpec
    settings: dict


def get_task(name: str, config: dict, seed: int = 0) -> DatasetTask:
    settings = config[name]
    target_range = tuple(settings["target_range"]) if settings.get("target_range") else None
    if name == "kimore":
        spec = ValidationSpec(
            dataset=kimore.NAME,
            exercise_id=kimore.EXERCISE_ID,
            label_kind=LabelKind.CTS,
            expected_channels=(),  # unknown until the official layout is verified
            min_frames=settings["min_frames"],
            target_range=target_range,
        )
        return DatasetTask(name, kimore.KIMOREAdapter(), spec, settings)
    if name == "uiprmd":
        spec = ValidationSpec(
            dataset=uiprmd.NAME,
            exercise_id=uiprmd.EXERCISE_ID,
            label_kind=LabelKind.BINARY_CORRECT,
            expected_channels=uiprmd.KINECT_POSITION_LAYOUT.channels,
            min_frames=settings["min_frames"],
            label_mapping=uiprmd.LABELS,
        )
        return DatasetTask(name, uiprmd.UIPRMDAdapter(), spec, settings)
    if name in ("synthetic", "synthetic_regression"):
        regression = name == "synthetic_regression"
        spec = ValidationSpec(
            dataset=synthetic.NAME,
            exercise_id="dev",
            label_kind=LabelKind.CTS if regression else LabelKind.BINARY_CORRECT,
            expected_channels=synthetic.LAYOUT.channels,
            min_frames=settings["min_frames"],
            label_mapping=None if regression else {0: "class0", 1: "class1"},
        )
        return DatasetTask(name, SyntheticAdapter(seed, spec.label_kind), spec, settings)
    raise KeyError(name)


def load_and_validate(task: DatasetTask, root: Path) -> ValidationResult:
    """Raises DatasetUnavailableError when the dataset is pending or absent."""
    if task.name == "uiprmd" and task.adapter.access_status(root) == AccessStatus.AVAILABLE:
        base = task.adapter.raw_root(root)
        release = base / uiprmd.AUDIT_VERSION
        if not (base / "SYNTHETIC").is_file() or release.exists():
            if release.is_dir() and not release.is_symlink() and not (base / "SYNTHETIC").exists():
                loaded = uiprmd.UIPRMDAdapter(uiprmd.AUDIT_VERSION).load(root)
                result = validate_dataset(loaded.recordings, task.spec, loaded.failures)
                if (
                    not loaded.ignored_files
                    and not result.exclusions
                    and not result.is_synthetic
                    and all(Path(r.source_path).parts[0] == uiprmd.AUDIT_VERSION for r in result.accepted)
                    and result.fingerprint == uiprmd.RAW_FINGERPRINT
                ):
                    return result
            raise DatasetUnavailableError(
                task.spec.dataset, AccessStatus.ACCESS_PENDING, "expected frozen Zenodo m07 position snapshot"
            )
    loaded = task.adapter.load(root)
    return validate_dataset(loaded.recordings, task.spec, loaded.failures, ignored_files=loaded.ignored_files)
