"""Shared synthetic fixtures: integrity, labelling and expected properties."""

from __future__ import annotations

import hashlib
import json
from itertools import pairwise
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SYNTHETIC = ROOT / "fixtures" / "synthetic"


def _load(name: str) -> dict:
    return json.loads((SYNTHETIC / name).read_text(encoding="utf-8"))


def test_manifest_hashes_match_files() -> None:
    manifest = _load("manifest.json")
    assert manifest["kind"] == "SYNTHETIC"
    for name, digest in manifest["files"].items():
        data = (SYNTHETIC / name).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(data).hexdigest() == digest, name


@pytest.mark.parametrize("name", ["angle_reference_61.json", "angle_paused_106.json"])
def test_fixtures_are_labelled_synthetic(name: str) -> None:
    fixture = _load(name)
    assert fixture["kind"] == "SYNTHETIC"
    assert "not a participant recording" in fixture["provenance"].lower()
    assert len(fixture["t_ms"]) == len(fixture["angles_deg"])
    assert fixture["t_ms"] == sorted(fixture["t_ms"])


def test_reference_fixture_matches_proposal() -> None:
    angles = _load("angle_reference_61.json")["angles_deg"]
    assert len(angles) == 61
    assert angles[0] == angles[-1] == 0
    assert max(angles) == 90


def test_paused_fixture_has_one_and_a_half_second_hold() -> None:
    fixture = _load("angle_paused_106.json")
    angles = fixture["angles_deg"]
    assert len(angles) == 106
    longest, run = 1, 1
    for prev, cur in pairwise(angles):
        run = run + 1 if cur == prev else 1
        longest = max(longest, run)
    assert (longest - 1) / fixture["sampling_hz"] == pytest.approx(1.5)
