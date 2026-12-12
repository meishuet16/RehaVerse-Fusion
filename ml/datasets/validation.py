"""Recording validation, inclusion policy and dataset fingerprint (P2).

Inclusion policy (applies before any split or model; never per model):

* checks run in a fixed order; a recording is excluded with its **first**
  failing reason (later failing reasons are listed in ``detail``), so counts by
  reason add up to the number of excluded recordings;
* **no imputation**: missing data are not permitted by any documented source
  procedure, so any NaN / inf value excludes the recording (``NONFINITE_VALUES``);
* ``min_frames`` is an engineering bound against truncated files, not a
  clinical criterion;
* duplicate recording keys exclude **every** copy; identical numeric content
  under different keys excludes every copy too (possible alias or
  mislabelled duplicate) rather than keeping an arbitrary one;
* parse failures are carried as exclusions so the population count is honest.

The fingerprint covers the accepted recordings (key, subject key, content hash,
label), the validation spec and the label mapping, so it changes whenever
inclusion, files or label mapping change.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np

from datasets.base import LabelKind, ParseFailure, ResearchRecording
from datasets.reasons import Exclusion, ExclusionReason

POLICY_VERSION = "inclusion-v2"


@dataclass(frozen=True)
class ValidationSpec:
    dataset: str
    exercise_id: str
    label_kind: LabelKind
    expected_channels: tuple[str, ...]
    min_frames: int
    label_mapping: Mapping[int, str] | None = None  # binary tasks
    target_range: tuple[float, float] | None = None  # only when the source documents one

    def as_dict(self) -> dict:
        return {
            "policy": POLICY_VERSION,
            "dataset": self.dataset,
            "exercise_id": self.exercise_id,
            "label_kind": self.label_kind.value,
            "expected_channels": list(self.expected_channels),
            "min_frames": self.min_frames,
            "label_mapping": {str(k): v for k, v in (self.label_mapping or {}).items()},
            "target_range": list(self.target_range) if self.target_range else None,
        }


@dataclass
class ValidationResult:
    spec: ValidationSpec
    accepted: list[ResearchRecording]
    exclusions: list[Exclusion]
    n_candidates: int
    fingerprint: str
    is_synthetic: bool
    ignored_files: int = 0
    extra: dict = field(default_factory=dict)

    def counts_by_reason(self) -> dict[str, int]:
        return dict(sorted(Counter(e.reason.value for e in self.exclusions).items()))


def _label_reasons(rec: ResearchRecording, spec: ValidationSpec) -> list[ExclusionReason]:
    if rec.label_kind is not spec.label_kind:
        return [ExclusionReason.INVALID_LABEL]
    if spec.label_kind is LabelKind.BINARY_CORRECT:
        allowed = set((spec.label_mapping or {0: "", 1: ""}).keys())
        ok = isinstance(rec.label, int) and not isinstance(rec.label, bool) and rec.label in allowed
        return [] if ok else [ExclusionReason.INVALID_LABEL]
    if rec.label is None:
        return [ExclusionReason.MISSING_TARGET]
    if isinstance(rec.label, bool) or not isinstance(rec.label, (int, float)):
        return [ExclusionReason.INVALID_LABEL]
    value = float(rec.label)
    if not math.isfinite(value):
        return [ExclusionReason.NONFINITE_TARGET]
    if spec.target_range and not spec.target_range[0] <= value <= spec.target_range[1]:
        return [ExclusionReason.TARGET_OUT_OF_RANGE]
    return []


def recording_reasons(rec: ResearchRecording, spec: ValidationSpec) -> list[ExclusionReason]:
    """All failing checks for one recording, in the fixed policy order."""
    reasons: list[ExclusionReason] = []
    if not rec.recording_key or not rec.recording_key.strip():
        reasons.append(ExclusionReason.MISSING_RECORDING)
    if rec.dataset != spec.dataset:
        reasons.append(ExclusionReason.WRONG_DATASET)
    if not rec.subject_key or not rec.subject_key.strip():
        reasons.append(ExclusionReason.MISSING_SUBJECT)
    if rec.exercise_id != spec.exercise_id:
        reasons.append(ExclusionReason.WRONG_EXERCISE)
    data = rec.data
    if not isinstance(data, np.ndarray) or data.ndim != 2 or data.shape[0] == 0:
        reasons.append(ExclusionReason.WRONG_SHAPE)
        return reasons + _label_reasons(rec, spec)
    if rec.layout.channels != spec.expected_channels or data.shape[1] != len(spec.expected_channels):
        reasons.append(ExclusionReason.CHANNEL_MISMATCH)
    if not np.issubdtype(data.dtype, np.number) or not np.isfinite(data).all():
        reasons.append(ExclusionReason.NONFINITE_VALUES)
    if data.shape[0] < spec.min_frames:
        reasons.append(ExclusionReason.TOO_SHORT)
    ts = rec.timestamps_s
    if ts is None:
        hz = rec.sample_rate_hz
        if not hz or not math.isfinite(hz) or hz <= 0:
            reasons.append(ExclusionReason.MISSING_TIMEBASE)
        elif 1 / hz > 0.25:
            reasons.append(ExclusionReason.LONG_GAP)
    else:
        try:
            ts = np.asarray(ts, dtype=np.float64)
        except (ValueError, TypeError):
            return reasons + [ExclusionReason.MISSING_TIMEBASE] + _label_reasons(rec, spec)
        if ts.ndim != 1 or ts.shape[0] != data.shape[0]:
            reasons.append(ExclusionReason.TIMESTAMP_LENGTH_MISMATCH)
        elif not np.isfinite(ts).all() or np.any(np.diff(ts) <= 0):
            reasons.append(ExclusionReason.TIMESTAMP_NOT_INCREASING)
        elif np.any(np.diff(ts) > 0.25):
            reasons.append(ExclusionReason.LONG_GAP)
    return reasons + _label_reasons(rec, spec)


def _exclusion(key: str, reasons: list[ExclusionReason]) -> Exclusion:
    rest = ",".join(r.value for r in reasons[1:])
    return Exclusion(key, reasons[0], f"also: {rest}" if rest else "")


def fingerprint(accepted: Sequence[ResearchRecording], spec: ValidationSpec) -> str:
    rows = sorted(
        (
            r.recording_key,
            r.subject_key,
            r.content_hash(),
            repr(r.label),
            r.dataset_version,
            r.is_synthetic,
            r.layout.units,
            r.layout.quantity,
            r.sample_rate_hz,
            None
            if r.timestamps_s is None
            else hashlib.sha256(np.asarray(r.timestamps_s, dtype="<f8").tobytes()).hexdigest(),
        )
        for r in accepted
    )
    payload = json.dumps({"spec": spec.as_dict(), "rows": rows}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


def validate_dataset(
    recordings: Sequence[ResearchRecording],
    spec: ValidationSpec,
    failures: Sequence[ParseFailure] = (),
    prior_exclusions: Sequence[Exclusion] = (),
    ignored_files: int = 0,
) -> ValidationResult:
    exclusions = [Exclusion(f.source_path, ExclusionReason(f.reason), f.detail) for f in failures]
    exclusions.extend(prior_exclusions)

    key_counts = Counter(r.recording_key for r in recordings)
    survivors: list[ResearchRecording] = []
    for rec in recordings:
        if key_counts[rec.recording_key] > 1:
            exclusions.append(_exclusion(rec.recording_key, [ExclusionReason.DUPLICATE_RECORDING_KEY]))
            continue
        reasons = recording_reasons(rec, spec)
        if reasons:
            exclusions.append(_exclusion(rec.recording_key, reasons))
        else:
            survivors.append(rec)

    by_content: dict[str, list[ResearchRecording]] = defaultdict(list)
    for rec in survivors:
        by_content[rec.content_hash()].append(rec)
    accepted = []
    for rec in survivors:
        if len(by_content[rec.content_hash()]) > 1:
            exclusions.append(_exclusion(rec.recording_key, [ExclusionReason.DUPLICATE_CONTENT]))
        else:
            accepted.append(rec)

    accepted.sort(key=lambda r: r.recording_key)
    n_candidates = len(recordings) + len(failures) + len(prior_exclusions)
    is_synthetic = any(r.is_synthetic for r in recordings)
    return ValidationResult(
        spec, accepted, exclusions, n_candidates, fingerprint(accepted, spec), is_synthetic, ignored_files
    )
