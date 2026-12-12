"""Exclusion reasons shared by parsers, target joins and validation (P2)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ExclusionReason(StrEnum):
    # file-level (parser)
    EMPTY_FILE = "EMPTY_FILE"
    MALFORMED_FILE = "MALFORMED_FILE"
    LABEL_PATH_CONFLICT = "LABEL_PATH_CONFLICT"  # folder and file name disagree on the label
    # sequence-level (validation)
    WRONG_SHAPE = "WRONG_SHAPE"
    CHANNEL_MISMATCH = "CHANNEL_MISMATCH"
    NONFINITE_VALUES = "NONFINITE_VALUES"
    MISSING_RECORDING = "MISSING_RECORDING"
    MISSING_TIMEBASE = "MISSING_TIMEBASE"
    LONG_GAP = "LONG_GAP"
    WRONG_DATASET = "WRONG_DATASET"
    TOO_SHORT = "TOO_SHORT"
    TIMESTAMP_LENGTH_MISMATCH = "TIMESTAMP_LENGTH_MISMATCH"
    TIMESTAMP_NOT_INCREASING = "TIMESTAMP_NOT_INCREASING"
    WRONG_EXERCISE = "WRONG_EXERCISE"
    MISSING_SUBJECT = "MISSING_SUBJECT"
    DUPLICATE_RECORDING_KEY = "DUPLICATE_RECORDING_KEY"
    DUPLICATE_CONTENT = "DUPLICATE_CONTENT"  # identical arrays under different keys (possible alias)
    # target-level (join / labels)
    MISSING_TARGET = "MISSING_TARGET"
    NONFINITE_TARGET = "NONFINITE_TARGET"
    TARGET_OUT_OF_RANGE = "TARGET_OUT_OF_RANGE"
    INVALID_LABEL = "INVALID_LABEL"
    DUPLICATE_LABEL = "DUPLICATE_LABEL"
    CONFLICTING_LABEL = "CONFLICTING_LABEL"
    AMBIGUOUS_JOIN = "AMBIGUOUS_JOIN"


@dataclass(frozen=True)
class Exclusion:
    recording_key: str  # local diagnostics only
    reason: ExclusionReason
    detail: str  # must not contain raw values, scores or participant identifiers
