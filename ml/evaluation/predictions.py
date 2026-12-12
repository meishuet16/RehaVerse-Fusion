"""Load and match held-out prediction sets (``eval-v1``). Fail-closed.

A prediction set is one model directory written by ``training/run_baselines.py``
or ``training/run_cnn.py``: ``manifest.json`` and ``predictions.csv``, with the
run's ``run_config.json`` one level up. Any missing file, malformed row,
non-finite value or duplicate recording raises ``ComparabilityError``.

Sets are comparable only if **all** of these hold:

* the same task, dataset fingerprint, split id, split hash and synthetic flag;
* every run's status is ``COMPLETED``;
* identical recording keys, with each recording's subject, fold and true
  target identical across models;
* no subject appears in more than one test fold;
* binary predictions use only the task's labels.

There is no silent subsetting: a mismatch rejects the comparison.
"""

from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

VERSION = "eval-v1"
REQUIRED_COLUMNS = ("recording_key", "subject_key", "fold", "model", "y_true", "y_pred")
MATCH_KEYS = (
    "task_kind",
    "task_id",
    "dataset",
    "dataset_version",
    "dataset_fingerprint",
    "split_id",
    "split_hash",
    "is_synthetic",
)


class ComparabilityError(ValueError):
    """Raised when prediction sets are malformed, incomplete or not comparable."""


@dataclass
class PredictionSet:
    model: str
    run_id: str
    manifest: dict
    run_config: dict
    keys: list[str]
    subjects: list[str]
    folds: list[str]
    y_true: np.ndarray
    y_pred: np.ndarray


@dataclass
class MatchedPredictions:
    task_id: str
    is_regression: bool
    is_synthetic: bool
    dataset: str
    dataset_version: str
    dataset_fingerprint: str
    split_id: str
    split_hash: str
    keys: list[str]
    subjects: np.ndarray
    folds: np.ndarray
    y_true: np.ndarray
    predictions: dict[str, np.ndarray]  # model -> aligned predictions
    sets: dict[str, PredictionSet] = field(repr=False, default_factory=dict)

    @property
    def models(self) -> list[str]:
        return list(self.predictions)


def _read_json(path: Path) -> dict:
    if not path.is_file():
        raise ComparabilityError(f"missing file: {path.name}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ComparabilityError(f"malformed JSON: {path.name}") from exc
    if not isinstance(data, dict):
        raise ComparabilityError(f"malformed JSON object: {path.name}")
    return data


def _finite(value: str, what: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ComparabilityError(f"non-numeric {what}") from exc
    if not math.isfinite(number):
        raise ComparabilityError(f"non-finite {what}")
    return number


def load_prediction_set(model_dir: Path) -> PredictionSet:
    model_dir = Path(model_dir)
    manifest = _read_json(model_dir / "manifest.json")
    run_config = _read_json(model_dir.parent / "run_config.json")
    path = model_dir / "predictions.csv"
    if not path.is_file():
        raise ComparabilityError(
            f"missing predictions for {model_dir.name} (status {manifest.get('status')})"
        )
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ComparabilityError(f"predictions missing columns {missing}")
        rows = list(reader)
    if not rows:
        raise ComparabilityError("empty predictions file")
    keys = [r["recording_key"] for r in rows]
    if len(set(keys)) != len(keys):
        raise ComparabilityError(f"{model_dir.name}: duplicate predictions for a recording")
    models = {r["model"] for r in rows}
    if models != {manifest.get("model")}:
        raise ComparabilityError(f"{model_dir.name}: model column does not match the manifest")
    if any(not r["subject_key"] or not r["fold"] for r in rows):
        raise ComparabilityError(f"{model_dir.name}: missing subject or fold")
    if not all(keys):
        raise ComparabilityError("missing recording key")
    if run_config.get("runner") in ("runner-v2", "cnn-runner-v2"):
        from common.splits import validate_split_manifest

        split = _read_json(model_dir.parent / "split.json")
        try:
            if split["split_hash"] != run_config["split_hash"] or split["split_id"] != run_config["split_id"]:
                raise ValueError("split changed")
            validate_split_manifest(
                split,
                [(r["recording_key"], r["subject_key"], r["y_true"]) for r in rows],
                dataset_fingerprint=run_config["dataset_fingerprint"],
                expected_folds=5,
                expected_dataset=run_config["dataset"],
            )
            placement = {key: f for f, v in split["folds"].items() for key in v["test_recordings"]}
            if any(placement[r["recording_key"]] != r["fold"] for r in rows):
                raise ValueError("fold changed")
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise ComparabilityError("predictions do not cover frozen split") from exc
    return PredictionSet(
        model=manifest["model"],
        run_id=str(manifest.get("run_id")),
        manifest=manifest,
        run_config=run_config,
        keys=keys,
        subjects=[r["subject_key"] for r in rows],
        folds=[r["fold"] for r in rows],
        y_true=np.asarray([_finite(r["y_true"], "y_true") for r in rows]),
        y_pred=np.asarray([_finite(r["y_pred"], "y_pred") for r in rows]),
    )


def match_prediction_sets(
    sets: list[PredictionSet], labels: tuple[int, ...] | None = None, expected_task: str | None = None
) -> MatchedPredictions:
    if not sets:
        raise ComparabilityError("no prediction sets given")
    names = [s.model for s in sets]
    if len(set(names)) != len(names):
        raise ComparabilityError("each model may appear only once in a comparison")
    ref = sets[0]
    for s in sets:
        if s.manifest.get("status") != "COMPLETED":
            raise ComparabilityError(f"{s.model}: status {s.manifest.get('status')!r} is not COMPLETED")
        for key in MATCH_KEYS:
            if s.run_config.get(key) != ref.run_config.get(key):
                raise ComparabilityError(f"{s.model}: {key} differs from {ref.model}; not comparable")
        if (
            not isinstance(s.run_config.get("is_synthetic"), bool)
            or s.manifest.get("is_synthetic") is not s.run_config["is_synthetic"]
        ):
            raise ComparabilityError("is_synthetic mismatch")
        if s.manifest.get("task_id") != ref.run_config.get("task_id"):
            raise ComparabilityError(f"{s.model}: manifest task differs from run config")
    task_id = ref.run_config["task_id"]
    if expected_task and task_id != expected_task:
        raise ComparabilityError(f"expected task {expected_task}, got {task_id}")

    order = sorted(ref.keys)
    ref_index = {k: i for i, k in enumerate(ref.keys)}
    subjects = np.asarray([ref.subjects[ref_index[k]] for k in order])
    folds = np.asarray([ref.folds[ref_index[k]] for k in order])
    y_true = np.asarray([ref.y_true[ref_index[k]] for k in order])

    fold_of: dict[str, str] = {}
    for subject, fold in zip(subjects, folds, strict=True):
        if fold_of.setdefault(subject, fold) != fold:
            raise ComparabilityError("a subject appears in more than one test fold (leakage)")

    predictions: dict[str, np.ndarray] = {}
    for s in sets:
        if sorted(s.keys) != order:
            raise ComparabilityError(f"{s.model}: held-out recordings differ from {ref.model}")
        idx = {k: i for i, k in enumerate(s.keys)}
        aligned = [idx[k] for k in order]
        if [s.subjects[i] for i in aligned] != subjects.tolist():
            raise ComparabilityError(f"{s.model}: subject assignment differs")
        if [s.folds[i] for i in aligned] != folds.tolist():
            raise ComparabilityError(f"{s.model}: fold assignment differs")
        if not np.array_equal(s.y_true[aligned], y_true):
            raise ComparabilityError(f"{s.model}: true targets differ")
        pred = s.y_pred[aligned]
        if labels is not None and (not set(pred) <= set(labels) or not set(y_true) <= set(labels)):
            raise ComparabilityError(f"{s.model}: prediction outside label set {labels}")
        predictions[s.model] = pred

    return MatchedPredictions(
        task_id=task_id,
        is_regression=labels is None,
        is_synthetic=bool(ref.run_config.get("is_synthetic")),
        dataset=str(ref.run_config.get("dataset")),
        dataset_version=str(ref.run_config.get("dataset_version")),
        dataset_fingerprint=str(ref.run_config.get("dataset_fingerprint")),
        split_id=str(ref.run_config.get("split_id")),
        split_hash=str(ref.run_config.get("split_hash")),
        keys=order,
        subjects=subjects,
        folds=folds,
        y_true=y_true,
        predictions=predictions,
        sets={s.model: s for s in sets},
    )
