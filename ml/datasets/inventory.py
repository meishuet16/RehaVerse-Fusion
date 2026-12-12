"""Local inventory and sanitized aggregate summary (P2).

* ``local_inventory`` lists every candidate with its key, subject key, length,
  label and exclusion reason. It may contain identifiers and individual
  targets, so it is written only under the ignored data root.
* ``sanitized_summary`` contains aggregates only: counts, exclusions by reason,
  length / duration quantiles, channel metadata and class counts or target
  mean / SD. No recording keys, subject keys, file paths, individual scores or
  raw values. Synthetic results are flagged ``development_only`` and are never
  an actual inventory.
"""

from __future__ import annotations

from collections import Counter

import numpy as np

from datasets.base import LabelKind
from datasets.validation import ValidationResult


def _quantiles(values: list[float]) -> dict | None:
    if not values:
        return None
    arr = np.asarray(values, dtype=np.float64)
    q = np.quantile(arr, [0.0, 0.25, 0.5, 0.75, 1.0])
    return {k: round(float(v), 3) for k, v in zip(("min", "q25", "median", "q75", "max"), q, strict=True)}


def local_inventory(result: ValidationResult) -> dict:
    rows = [
        {
            "recording_key": r.recording_key,
            "subject_key": r.subject_key,
            "source_subject_id": r.source_subject_id,
            "source_path": r.source_path,
            "n_frames": r.n_frames,
            "dataset_version": r.dataset_version,
            "units": r.layout.units,
            "channel_source": r.layout.source,
            "sample_rate_hz": r.sample_rate_hz,
            "duration_s": r.duration_s,
            "timestamps_s": None if r.timestamps_s is None else list(map(float, r.timestamps_s)),
            "numeric_sha256": r.content_hash(),
            "is_synthetic": r.is_synthetic,
            "label": r.label,
            "status": "ACCEPTED",
        }
        for r in result.accepted
    ]
    rows += [
        {"recording_key": e.recording_key, "status": "EXCLUDED", "reason": e.reason.value, "detail": e.detail}
        for e in result.exclusions
    ]
    return {
        "LOCAL_ONLY": "may contain identifiers and individual targets; never commit or publish",
        "dataset": result.spec.dataset,
        "is_synthetic": result.is_synthetic,
        "fingerprint": result.fingerprint,
        "spec": result.spec.as_dict(),
        "recordings": rows,
    }


def sanitized_summary(result: ValidationResult) -> dict:
    acc = result.accepted
    spec = result.spec
    per_subject = Counter(r.subject_key for r in acc)
    durations = [d for d in (r.duration_s for r in acc) if d is not None]
    summary: dict = {
        "dataset": spec.dataset,
        "dataset_version": acc[0].dataset_version if acc else None,
        "exercise_id": spec.exercise_id,
        "label_kind": spec.label_kind.value,
        "is_synthetic": result.is_synthetic,
        "development_only": result.is_synthetic,
        "inclusion_policy": spec.as_dict()["policy"],
        "fingerprint": result.fingerprint,
        "candidates": result.n_candidates,
        "ignored_files_outside_task": result.ignored_files,
        "eligible_recordings": len(acc),
        "eligible_subjects": len(per_subject),
        "recordings_per_subject": _quantiles([float(v) for v in per_subject.values()]),
        "excluded_recordings": len(result.exclusions),
        "excluded_by_reason": result.counts_by_reason(),
        "missingness": {
            "excluded_nonfinite_values": result.counts_by_reason().get("NONFINITE_VALUES", 0),
            "excluded_missing_target": result.counts_by_reason().get("MISSING_TARGET", 0),
            "imputation": "none",
        },
        "frames": _quantiles([float(r.n_frames) for r in acc]),
        "duration_s": _quantiles(durations),
        "channels": {
            "count": len(spec.expected_channels),
            "joints": list(acc[0].layout.joints) if acc else [],
            "components": list(acc[0].layout.components) if acc else [],
            "units": acc[0].layout.units if acc else None,
            "layout_source": acc[0].layout.source if acc else None,
        },
    }
    if spec.label_kind is LabelKind.BINARY_CORRECT:
        mapping = spec.label_mapping or {}
        counts = Counter(int(r.label) for r in acc)  # type: ignore[arg-type]
        summary["class_counts"] = {mapping.get(k, str(k)): counts.get(k, 0) for k in sorted(mapping)}
    else:
        values = np.asarray([float(r.label) for r in acc], dtype=np.float64)  # type: ignore[arg-type]
        summary["target"] = {
            "n": int(values.size),
            "mean": round(float(values.mean()), 3) if values.size else None,
            "sd": round(float(values.std(ddof=1)), 3) if values.size > 1 else None,
        }
    return summary
