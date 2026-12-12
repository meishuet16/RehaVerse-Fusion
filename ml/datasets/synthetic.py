"""DEVELOPMENT-ONLY synthetic data for exercising adapters, validation and splits.

Nothing produced here is real data, an official layout or a benchmark result.
Every recording carries ``is_synthetic=True`` and dataset ``SYNTHETIC_DEV`` (or
writes files in the *paper-documented* UI-PRMD naming for parser tests only).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from datasets.base import ChannelLayout, LabelKind, ResearchRecording, subject_key

NAME = "SYNTHETIC_DEV"
LAYOUT = ChannelLayout(
    joints=tuple(f"joint{i}" for i in range(4)),
    components=("c0", "c1", "c2"),
    quantity="position",
    units=None,
    source="synthetic, development only",
)


def make_recordings(
    n_subjects: int = 12,
    per_subject: int = 2,
    label_kind: LabelKind = LabelKind.BINARY_CORRECT,
    seed: int = 0,
    exercise_id: str = "dev",
) -> list[ResearchRecording]:
    rng = np.random.default_rng(seed)
    out = []
    for s in range(n_subjects):
        source = f"dev{s:03d}"
        for r in range(per_subject):
            length = int(rng.integers(40, 120))
            label: float | int = (
                r % 2 if label_kind is LabelKind.BINARY_CORRECT else float(rng.uniform(0, 50))
            )
            out.append(
                ResearchRecording(
                    recording_key=f"{source}_r{r}",
                    subject_key=subject_key(NAME, source),
                    dataset=NAME,
                    dataset_version="dev",
                    exercise_id=exercise_id,
                    data=rng.normal(size=(length, LAYOUT.width)),
                    layout=LAYOUT,
                    label_kind=label_kind,
                    label=label,
                    sample_rate_hz=30.0,
                    is_synthetic=True,
                    source_subject_id=source,
                )
            )
    return out


def write_uiprmd_tree(raw_root: Path, subjects: int = 10, episodes: int = 3, frames: int = 40, seed: int = 0):
    """Write synthetic files using the naming documented in Vakanski et al. 2018 (tests only)."""
    rng = np.random.default_rng(seed)
    raw_root.mkdir(parents=True, exist_ok=True)
    (raw_root / "SYNTHETIC").touch()
    width = 22 * 3
    for inc, folder in ((False, "Segmented Movements"), (True, "Incorrect Movements/Segmented Movements")):
        target = raw_root / folder / "Kinect" / "Positions"
        target.mkdir(parents=True, exist_ok=True)
        for s in range(1, subjects + 1):
            for e in range(1, episodes + 1):
                name = f"m07_s{s:02d}_e{e:02d}_positions{'_inc' if inc else ''}.txt"
                np.savetxt(target / name, rng.normal(size=(frames, width)), delimiter=",", fmt="%.4f")
    return raw_root
