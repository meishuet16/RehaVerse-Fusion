"""Subject-grouped split manifests: generation, validation and freezing.

A split manifest maps each outer fold to its held-out (pseudonymous) subject
keys and the recordings of those subjects. Folds are assigned per **subject**,
never per recording or frame, so linked repetitions of one person always stay
in the same fold.

Guarantees checked by ``validate_split_manifest``:

* exactly the expected number of folds, none empty;
* every eligible subject in exactly one test fold and no unknown subjects;
* every eligible recording in exactly one test fold, the fold of its subject;
* train/test subject intersection empty in every fold;
* the manifest was built from the same dataset fingerprint;
* optionally, every required class present in each fold's train and test set.

Inner validation splits (for early stopping) are frozen here, only from a
fold's training subjects. A split is frozen once written: changing data
changes the fingerprint and requires a new ``split_id`` and fair reruns.
"""

from __future__ import annotations

import hashlib
import json
import random
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

STRATEGY = "subject_grouped_kfold"


class SplitLeakageError(ValueError):
    """Raised when a subject or recording would leak between training and evaluation."""


def validate_subject_folds(folds: Mapping[str, Sequence[str]], expected_folds: int | None = None) -> None:
    if expected_folds is not None and len(folds) != expected_folds:
        raise ValueError(f"expected {expected_folds} folds, found {len(folds)}")
    seen: dict[str, str] = {}
    for fold, subjects in folds.items():
        if not subjects:
            raise ValueError(f"fold {fold!r} has no test subjects")
        for subject in subjects:
            if subject in seen:
                raise SplitLeakageError(
                    f"subject {subject!r} appears in folds {seen[subject]!r} and {fold!r}"
                )
            seen[subject] = fold


def make_subject_folds(subject_keys: Iterable[str], n_folds: int, seed: int) -> dict[str, list[str]]:
    """Deterministic: sorted unique keys, seeded shuffle, round-robin assignment."""
    subjects = sorted(set(subject_keys))
    if n_folds < 2:
        raise ValueError("n_folds must be at least 2")
    if len(subjects) < n_folds:
        raise ValueError(f"{len(subjects)} subjects cannot fill {n_folds} folds")
    random.Random(seed).shuffle(subjects)
    folds: dict[str, list[str]] = {f"fold{i}": [] for i in range(n_folds)}
    for i, subject in enumerate(subjects):
        folds[f"fold{i % n_folds}"].append(subject)
    return {name: sorted(members) for name, members in folds.items()}


def validation_subjects(subjects: Iterable[str], seed: int, fraction: float = 0.2) -> list[str]:
    pool = sorted(set(subjects))
    if len(pool) < 2 or not 0 < fraction < 0.5:
        raise ValueError("insufficient training subjects or invalid fraction")
    random.Random(seed).shuffle(pool)
    return sorted(pool[: max(1, round(len(pool) * fraction))])


def build_split_manifest(
    records: Sequence[tuple[str, str, Any]],
    *,
    split_id: str,
    dataset: str,
    dataset_fingerprint: str,
    n_folds: int,
    seed: int,
) -> dict:
    """``records`` are ``(recording_key, subject_key, label)`` for eligible recordings."""
    folds = make_subject_folds((s for _, s, _ in records), n_folds, seed)
    fold_of = {s: f for f, members in folds.items() for s in members}
    test_recordings: dict[str, list[str]] = defaultdict(list)
    for key, subject, _ in records:
        test_recordings[fold_of[subject]].append(key)
    manifest = {
        "split_id": split_id,
        "strategy": STRATEGY,
        "dataset": dataset,
        "dataset_fingerprint": dataset_fingerprint,
        "n_folds": n_folds,
        "seed": seed,
        "folds": {
            f: {
                "validation_subjects": validation_subjects(set(fold_of) - set(folds[f]), seed + int(f[4:])),
                "test_subjects": folds[f],
                "test_recordings": sorted(test_recordings[f]),
            }
            for f in sorted(folds)
        },
    }
    manifest["split_hash"] = split_hash(manifest)
    return manifest


def split_hash(manifest: Mapping[str, Any]) -> str:
    payload = {k: v for k, v in manifest.items() if k != "split_hash"}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def validate_split_manifest(
    manifest: Mapping[str, Any],
    records: Sequence[tuple[str, str, Any]],
    *,
    dataset_fingerprint: str,
    expected_folds: int,
    required_classes: set | None = None,
    expected_settings: Mapping | None = None,
    expected_dataset: str | None = None,
) -> None:
    if not isinstance(manifest, dict) or not isinstance(manifest.get("folds"), dict):
        raise TypeError("invalid manifest")
    if expected_settings and any(
        manifest.get(k) != expected_settings[k] for k in ("seed", "n_folds", "split_id")
    ):
        raise ValueError("wrong split configuration")
    if expected_dataset and manifest.get("dataset") != expected_dataset:
        raise ValueError("wrong dataset")
    if manifest.get("strategy") != STRATEGY:
        raise ValueError(f"strategy must be {STRATEGY!r}")
    if manifest.get("dataset_fingerprint") != dataset_fingerprint:
        raise ValueError("dataset fingerprint changed: build a new split version and rerun every model")
    if manifest.get("split_hash") != split_hash(manifest):
        raise SplitLeakageError("split_hash does not match fold contents (manifest edited?)")
    folds = manifest["folds"]
    validate_subject_folds({f: v["test_subjects"] for f, v in folds.items()}, expected_folds)

    subject_of = {}
    for key, subject, _ in records:
        if key in subject_of:
            raise SplitLeakageError(f"recording {key!r} listed twice in the eligible population")
        subject_of[key] = subject
    eligible_subjects = set(subject_of.values())
    fold_of_subject = {s: f for f, v in folds.items() for s in v["test_subjects"]}
    if set(fold_of_subject) != eligible_subjects:
        missing = len(eligible_subjects - set(fold_of_subject))
        unknown = len(set(fold_of_subject) - eligible_subjects)
        raise ValueError(f"subject coverage mismatch: {missing} missing, {unknown} unknown")

    placed = Counter(k for v in folds.values() for k in v["test_recordings"])
    if set(placed) != set(subject_of) or any(c != 1 for c in placed.values()):
        raise SplitLeakageError("every eligible recording must appear in exactly one test fold")
    for fold, v in folds.items():
        test_subjects = set(v["test_subjects"])
        for key in v["test_recordings"]:
            if fold_of_subject[subject_of[key]] != fold:
                raise SplitLeakageError(f"recording placed outside its subject's fold {fold!r}")
        train_subjects = eligible_subjects - test_subjects
        if train_subjects & test_subjects:
            raise SplitLeakageError(f"train/test subject overlap in {fold!r}")

    rebuilt = build_split_manifest(
        records,
        split_id=manifest["split_id"],
        dataset=manifest["dataset"],
        dataset_fingerprint=dataset_fingerprint,
        n_folds=expected_folds,
        seed=manifest["seed"],
    )
    if rebuilt != manifest:
        raise SplitLeakageError("fold assignments do not match seeded regeneration")
    if required_classes:
        label_of = {k: label for k, _, label in records}
        for fold, v in folds.items():
            test = {label_of[k] for k in v["test_recordings"]}
            train = {label_of[k] for k in subject_of if k not in set(v["test_recordings"])}
            if not required_classes <= test or not required_classes <= train:
                raise ValueError(f"fold {fold!r} lacks a required class in train or test")


def split_summary(manifest: Mapping[str, Any], records: Sequence[tuple[str, str, Any]]) -> dict:
    """Publishable aggregate: ids, seed, hash and per-fold counts only."""
    label_of = {k: label for k, _, label in records}
    total = len(records)
    folds = {}
    for fold, v in manifest["folds"].items():
        labels = Counter(str(label_of[k]) for k in v["test_recordings"])
        folds[fold] = {
            "test_subjects": len(v["test_subjects"]),
            "test_recordings": len(v["test_recordings"]),
            "train_recordings": total - len(v["test_recordings"]),
        }
        if all(isinstance(label_of[k], int) for k in v["test_recordings"]):
            folds[fold]["test_class_counts"] = dict(sorted(labels.items()))
    return {
        "split_id": manifest["split_id"],
        "strategy": manifest["strategy"],
        "dataset": manifest["dataset"],
        "dataset_fingerprint": manifest["dataset_fingerprint"],
        "n_folds": manifest["n_folds"],
        "seed": manifest["seed"],
        "split_hash": manifest["split_hash"],
        "folds": folds,
    }
