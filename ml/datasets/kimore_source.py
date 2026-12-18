"""Es1 Drive audit. Keep subject/exercise scores separate from trial data."""

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from openpyxl import load_workbook

from datasets.reasons import ExclusionReason as Reason
from datasets.targets import TargetRow

HEADERS = ("Subject ID", *(f"clinical {kind} Ex#{i}" for kind in ("TS", "PO", "CF") for i in range(1, 6)))
JOINTS = (
    "spine_base",
    "spine_mid",
    "neck",
    "head",
    "left_shoulder",
    "left_elbow",
    "left_wrist",
    "left_hand",
    "right_shoulder",
    "right_elbow",
    "right_wrist",
    "right_hand",
    "left_hip",
    "left_knee",
    "left_ankle",
    "left_foot",
    "right_hip",
    "right_knee",
    "right_ankle",
    "right_foot",
    "spine_shoulder",
    "left_hand_tip",
    "left_thumb",
    "right_hand_tip",
    "right_thumb",
)


def clinical_row(path: Path) -> TargetRow:
    book = load_workbook(path, read_only=True)
    try:
        if book.sheetnames != ["Foglio1"]:
            raise ValueError("unexpected clinical sheets")
        header, row = book.active.values
        if header != HEADERS or not isinstance(row[0], str) or not row[0].strip():
            raise ValueError("unexpected clinical schema")
        return TargetRow(row[0].strip(), "Es1", row[1], str(path))
    finally:
        book.close()


def read_pair(position: Path, clock: Path):
    """Return XYZ, opaque fourth fields and raw ticks. Drop only aligned blank rows."""

    def rows(path):
        with path.open(encoding="utf-8-sig", newline="") as f:
            yield from csv.reader(f, strict=True)

    frames = []
    ticks = []
    for frame, tick in zip(rows(position), rows(clock), strict=True):
        if not frame and not tick:
            continue
        if len(frame) != 101 or len(tick) != 2 or frame[-1] or tick[-1]:
            raise ValueError("inconsistent Es1 rows")
        frames.append(frame[:-1])
        ticks.append(int(tick[0]))
    data = np.asarray(frames, dtype=float).reshape(-1, len(JOINTS), 4)
    time = np.asarray(ticks, dtype=np.int64)
    if len(time) < 2 or np.any(time[1:] <= time[:-1]):
        raise ValueError("invalid timestamp sequence")
    if not np.isfinite(data).all() or not np.isin(data[:, :, 3], [0, 1, 2]).all():
        raise ValueError("invalid joint data")
    return data[:, :, :3], data[:, :, 3], time


def inspect_es1(base: Path):
    """Count first exclusions across ALL streams before filtering repeats or bad IDs."""
    files = sorted(p for p in base.rglob("*") if p.is_file())
    if not files or any(not p.resolve().is_relative_to(base.resolve()) for p in files):
        raise ValueError("missing or unsafe snapshot")
    hashes = {p.relative_to(base).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    scores = defaultdict(list)
    streams = {}
    mismatched = set()
    seen = set()
    for folder in sorted(base.glob("*/*/*/Es1")):
        key = folder.parent.name
        if key in streams:
            raise ValueError("duplicate folder identity")
        book = folder / "Label" / f"ClinicalAssessment_{key}.xlsx"
        row = clinical_row(book)
        seen.add(book)
        scores[row.source_subject_id].append(row.value)
        if row.source_subject_id != key:
            mismatched.add(key)
        streams[key] = sorted(folder.glob("Raw/JointPosition*.csv"))
    parsed = {}
    contents = Counter()
    for paths in streams.values():
        for path in paths:
            clock = path.with_name(path.name.replace("JointPosition", "TimeStamp"))
            seen.add(path)
            if not clock.is_file():
                continue
            seen.add(clock)
            try:
                xyz, _, _ = read_pair(path, clock)
            except (ValueError, OverflowError, csv.Error):
                continue
            digest = hashlib.sha256(xyz.tobytes()).digest()
            contents[digest] += 1
            parsed[path] = digest
    if seen != set(files):
        raise ValueError("unexpected or unpaired snapshot files")
    counts = Counter()
    for key, paths in streams.items():
        values = scores.get(key, [])
        for path in paths:
            if len(paths) > 1:
                reason = Reason.AMBIGUOUS_JOIN
            elif key in mismatched:
                reason = Reason.LABEL_PATH_CONFLICT
            elif len(values) > 1:
                reason = Reason.CONFLICTING_LABEL if len(set(values)) > 1 else Reason.DUPLICATE_LABEL
            elif not values or type(values[0]) not in (float, int) or not np.isfinite(values[0]):
                reason = Reason.MISSING_TARGET
            elif path not in parsed:
                reason = Reason.MALFORMED_FILE
            elif contents[parsed[path]] > 1:
                reason = Reason.DUPLICATE_CONTENT
            else:
                reason = "structural_candidate"
            counts[reason] += 1
    return {
        "snapshot": hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest(),
        "subjects": len(streams),
        "recordings": sum(counts.values()),
        "parsed": len(parsed),
        "missing_ids": len(streams.keys() - scores.keys()),
        "unmatched_rows": sum(len(v) for k, v in scores.items() if not streams.get(k)),
        "duplicate_streams": len(parsed) - len(contents),
        "first_outcome": dict(counts),
    }


if __name__ == "__main__":
    from common.data_workspace import data_root

    print(json.dumps(inspect_es1(data_root() / "raw" / "kimore"), indent=2))
