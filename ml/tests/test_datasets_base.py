"""Canonical research recording interface tests (synthetic arrays only)."""

from __future__ import annotations

import numpy as np

from datasets.base import AXES, ChannelLayout, LabelKind, ResearchRecording, subject_key

LAYOUT = ChannelLayout(
    joints=("a", "b"), components=("c0", "c1", "c2"), quantity="position", units=None, source="synthetic"
)


def _rec(data, **kw) -> ResearchRecording:
    base = {
        "recording_key": "r1",
        "subject_key": subject_key("SYN", "s1"),
        "dataset": "SYN",
        "dataset_version": "dev",
        "exercise_id": "e1",
        "data": data,
        "layout": LAYOUT,
        "label_kind": LabelKind.CTS,
        "label": 1.0,
        "is_synthetic": True,
    }
    base.update(kw)
    return ResearchRecording(**base)


def test_axis_convention_and_channel_order():
    assert AXES == ("time", "channel")
    assert LAYOUT.channels == ("a:c0", "a:c1", "a:c2", "b:c0", "b:c1", "b:c2")
    assert LAYOUT.width == 6


def test_subject_key_is_stable_pseudonymous_and_dataset_scoped():
    key = subject_key("UIPRMD", "s01")
    assert key == subject_key("UIPRMD", "s01")
    assert "s01" not in key
    assert key != subject_key("KIMORE", "s01")


def test_duration_prefers_timestamps_then_sample_rate():
    data = np.zeros((31, 6))
    assert _rec(data, sample_rate_hz=30.0).duration_s == 1.0  # 31 samples span 30 intervals
    ts = np.linspace(0.0, 2.0, 31)
    assert _rec(data, sample_rate_hz=30.0, timestamps_s=ts).duration_s == 2.0
    assert _rec(data).duration_s is None


def test_content_hash_detects_identical_arrays_only():
    a = _rec(np.ones((5, 6)))
    b = _rec(np.ones((5, 6)), recording_key="r2")
    c = _rec(np.ones((6, 5)), recording_key="r3")
    assert a.content_hash() == b.content_hash()
    assert a.content_hash() != c.content_hash()


def test_local_diagnostic_fields_are_hidden_from_repr():
    rec = _rec(np.zeros((2, 6)), source_subject_id="s01", source_path="x/s01.txt")
    assert "s01" not in repr(rec)
