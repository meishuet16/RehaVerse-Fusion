"""Subject-grouped split-manifest validation.

A split manifest maps each fold to its held-out subject IDs (pseudonymous).
Validation ensures no subject appears in more than one test fold — the
property that prevents subject leakage between training and evaluation.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence


class SplitLeakageError(ValueError):
    """Raised when a subject is assigned to more than one test fold."""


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
