"""UI-PRMD raw m07 adapter (fallback task ``UIPRMD_M07_BINARY``).

Format source: Vakanski et al., *Data* 3(1):2, 2018 (doi:10.3390/data3010002),
Sections 2–3 and Zenodo 23104965 v1.0. The raw schema audit is separate
from training. The paper gives waist positions in the sensor frame and the
remaining positions relative to parents. Do not treat them as global points.

Documented facts used here:

* top-level ``Kinect`` and ``Vicon`` folders, each with positions / angles;
* ASCII text, comma-delimited, one row per frame;
* segmented episodes named ``mXX_sYY_eZZ_positions`` (full-length files omit
  ``_eZZ``); incorrect episodes live under "Incorrect Segmented Movements" with an
  ``_inc`` suffix;
* Kinect: 22 joints (Table 2 order), nominal 30 Hz, physical scale unresolved despite reported mm.

Scope: Kinect **positions**, movement **m07** (standing shoulder abduction),
**segmented** episodes. Labels are binary only (0 = correct, 1 = suboptimal):
the dataset gives no per-episode error type, so none is inferred. The column
order of the three components per joint is not stated in the paper; they are
named ``c0..c2`` rather than assumed to be x/y/z.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from datasets.base import (
    AccessStatus,
    ChannelLayout,
    DatasetUnavailableError,
    LabelKind,
    LoadResult,
    ParseFailure,
    ResearchRecording,
    subject_key,
)
from datasets.reasons import ExclusionReason

NAME = "UIPRMD"
TASK_ID = "UIPRMD_M07_BINARY"
EXERCISE_ID = "m07"
AUDIT_VERSION = "zenodo-23104965-v1.0"
RAW_FINGERPRINT = "b500a65a851868b563213f93670c43ae5b5adba45b89ef9fd2983a12eb34fcae"
SAMPLE_RATE_HZ = 30.0
LABELS = {0: "correct", 1: "suboptimal"}

KINECT_JOINTS = (
    "waist",
    "spine",
    "chest",
    "neck",
    "head",
    "head_tip",
    "left_collar",
    "left_upper_arm",
    "left_forearm",
    "left_hand",
    "right_collar",
    "right_upper_arm",
    "right_forearm",
    "right_hand",
    "left_upper_leg",
    "left_lower_leg",
    "left_foot",
    "left_leg_toes",
    "right_upper_leg",
    "right_lower_leg",
    "right_foot",
    "right_leg_toes",
)

KINECT_POSITION_LAYOUT = ChannelLayout(
    joints=KINECT_JOINTS,
    components=("c0", "c1", "c2"),
    quantity="position",
    units="source units",
    source="Vakanski et al. 2018, Sec. 3 and Table 2 (raw export, scale unresolved)",
)

FILE_RE = re.compile(
    r"^m(?P<movement>\d{2})_s(?P<subject>\d{2})(?:_e(?P<episode>\d{2}))?_(?P<quantity>positions|angles)"
    r"(?P<inc>_inc)?\.txt$",
    re.IGNORECASE,
)


def _sensor(parts: tuple[str, ...]) -> str | None:
    lowered = [p.lower() for p in parts]
    if "kinect" in lowered:
        return "kinect"
    if "vicon" in lowered:
        return "vicon"
    return None


def _in_incorrect_folder(parts: tuple[str, ...]) -> bool:
    return any("incorrect" in p.lower() for p in parts)


class UIPRMDAdapter:
    name = NAME
    task_id = TASK_ID

    def __init__(self, dataset_version: str = "unverified") -> None:
        self.dataset_version = dataset_version

    @staticmethod
    def raw_root(root: Path) -> Path:
        return root / "raw" / "uiprmd"

    def access_status(self, root: Path) -> AccessStatus:
        base = self.raw_root(root)
        if base.is_dir() and any(base.rglob("*.txt")):
            return AccessStatus.AVAILABLE
        return AccessStatus.NOT_FOUND

    def load(self, root: Path) -> LoadResult:
        base = self.raw_root(root)
        if self.access_status(root) is not AccessStatus.AVAILABLE:
            raise DatasetUnavailableError(NAME, AccessStatus.NOT_FOUND, f"no .txt files under {base}")
        recordings: list[ResearchRecording] = []
        failures: list[ParseFailure] = []
        ignored = 0
        for path in sorted(base.rglob("*.txt")):
            rel = path.relative_to(base)
            match = FILE_RE.match(path.name)
            folder_parts = rel.parts[:-1]
            if (
                match is None
                or match["movement"] != "07"
                or match["episode"] is None
                or match["quantity"].lower() != "positions"
                or _sensor(folder_parts) != "kinect"
            ):
                ignored += 1
                continue
            outcome = self._parse(path, rel, match, folder_parts)
            if isinstance(outcome, ParseFailure):
                failures.append(outcome)
            else:
                recordings.append(outcome)
        return LoadResult(NAME, self.dataset_version, recordings, failures, ignored)

    def _parse(
        self, path: Path, rel: Path, match: re.Match[str], folder_parts: tuple[str, ...]
    ) -> ResearchRecording | ParseFailure:
        rel_str = rel.as_posix()
        name_inc = match["inc"] is not None
        if name_inc != _in_incorrect_folder(folder_parts):
            return ParseFailure(rel_str, ExclusionReason.LABEL_PATH_CONFLICT, "folder and suffix disagree")
        if path.is_symlink() or not path.resolve().is_relative_to(path.parents[len(rel.parts) - 1].resolve()):
            return ParseFailure(rel_str, ExclusionReason.MALFORMED_FILE, "unsafe path")
        if path.stat().st_size == 0:
            return ParseFailure(rel_str, ExclusionReason.EMPTY_FILE, "zero bytes")
        try:
            data = np.loadtxt(path, delimiter=",", dtype=np.float64, ndmin=2)
        except (ValueError, OSError) as exc:
            return ParseFailure(rel_str, ExclusionReason.MALFORMED_FILE, type(exc).__name__)
        if data.size == 0:
            return ParseFailure(rel_str, ExclusionReason.EMPTY_FILE, "no numeric rows")
        source_subject = f"s{match['subject']}"
        label = 1 if name_inc else 0
        key = f"m07_{source_subject}_e{match['episode']}_{LABELS[label]}"
        return ResearchRecording(
            recording_key=key,
            subject_key=subject_key(NAME, source_subject),
            dataset=NAME,
            dataset_version=self.dataset_version,
            exercise_id=f"m{match['movement']}",
            data=data,
            layout=KINECT_POSITION_LAYOUT,
            label_kind=LabelKind.BINARY_CORRECT,
            label=label,
            sample_rate_hz=SAMPLE_RATE_HZ,
            is_synthetic=(path.parents[len(rel.parts) - 1] / "SYNTHETIC").is_file(),
            source_subject_id=source_subject,
            source_path=rel_str,
        )
