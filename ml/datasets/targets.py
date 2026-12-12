"""Explicit recording-to-target join (layout-independent; used for KIMORE cTS).

Rules, applied per subject for the requested exercise:

* recordings for another exercise -> ``WRONG_EXERCISE``;
* recording without a source subject id -> ``MISSING_SUBJECT``;
* more than one recording for the subject -> every one ``AMBIGUOUS_JOIN``;
* no target row -> ``MISSING_TARGET``;
* more than one target row: identical values -> ``DUPLICATE_LABEL``, differing
  values -> ``CONFLICTING_LABEL`` (never averaged, never first-wins);
* empty / non-numeric value -> ``MISSING_TARGET``; NaN/inf -> ``NONFINITE_TARGET``;
* outside ``target_range`` (only when the source documents one) ->
  ``TARGET_OUT_OF_RANGE``.

Target rows for other exercises are ignored, not errors.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, replace

from datasets.base import ResearchRecording
from datasets.reasons import Exclusion, ExclusionReason


@dataclass(frozen=True)
class TargetRow:
    source_subject_id: str
    exercise_id: str
    value: object  # raw cell value; parsed here
    row_ref: str  # local diagnostics only (e.g. file + row number)


@dataclass
class JoinResult:
    joined: list[ResearchRecording]
    exclusions: list[Exclusion]
    unmatched_target_rows: int  # rows for the exercise with no recording


def _as_float(value: object) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def join_targets(
    recordings: Sequence[ResearchRecording],
    rows: Sequence[TargetRow],
    exercise_id: str,
    target_range: tuple[float, float] | None = None,
) -> JoinResult:
    exclusions: list[Exclusion] = []
    by_subject: dict[str, list[ResearchRecording]] = defaultdict(list)
    for rec in recordings:
        if rec.exercise_id != exercise_id:
            exclusions.append(
                Exclusion(rec.recording_key, ExclusionReason.WRONG_EXERCISE, "exercise mismatch")
            )
        elif not rec.source_subject_id:
            exclusions.append(Exclusion(rec.recording_key, ExclusionReason.MISSING_SUBJECT, "no subject id"))
        else:
            by_subject[rec.source_subject_id].append(rec)

    rows_by_subject: dict[str, list[TargetRow]] = defaultdict(list)
    for row in rows:
        if row.exercise_id == exercise_id:
            rows_by_subject[row.source_subject_id].append(row)

    joined: list[ResearchRecording] = []
    for subject, recs in sorted(by_subject.items()):
        if len(recs) > 1:
            exclusions.extend(
                Exclusion(
                    r.recording_key, ExclusionReason.AMBIGUOUS_JOIN, f"{len(recs)} recordings for subject"
                )
                for r in recs
            )
            continue
        rec = recs[0]
        subject_rows = rows_by_subject.get(subject, [])
        if not subject_rows:
            exclusions.append(Exclusion(rec.recording_key, ExclusionReason.MISSING_TARGET, "no target row"))
            continue
        if len(subject_rows) > 1:
            parsed = {_as_float(r.value) for r in subject_rows}
            reason = (
                ExclusionReason.DUPLICATE_LABEL if len(parsed) == 1 else ExclusionReason.CONFLICTING_LABEL
            )
            exclusions.append(Exclusion(rec.recording_key, reason, f"{len(subject_rows)} target rows"))
            continue
        value = _as_float(subject_rows[0].value)
        if value is None:
            exclusions.append(
                Exclusion(rec.recording_key, ExclusionReason.MISSING_TARGET, "empty/non-numeric")
            )
        elif not math.isfinite(value):
            exclusions.append(Exclusion(rec.recording_key, ExclusionReason.NONFINITE_TARGET, "non-finite"))
        elif target_range is not None and not (target_range[0] <= value <= target_range[1]):
            exclusions.append(
                Exclusion(rec.recording_key, ExclusionReason.TARGET_OUT_OF_RANGE, "outside range")
            )
        else:
            joined.append(replace(rec, label=value))

    unmatched = sum(1 for s in rows_by_subject if s not in by_subject)
    return JoinResult(joined, exclusions, unmatched)
