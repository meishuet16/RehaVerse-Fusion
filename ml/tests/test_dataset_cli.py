"""CLI and summary tests. Synthetic development data only; outputs are not inventories."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import p2_dataset as cli

from datasets import synthetic


def test_help_exits_zero(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--help"])
    assert exc.value.code == 0


def test_kimore_reports_access_pending(tmp_path, capsys):
    code = cli.main(["validate", "--dataset", "kimore", "--data-root", str(tmp_path)])
    assert code == cli.EXIT_UNAVAILABLE
    assert "ACCESS_PENDING" in capsys.readouterr().err


def test_uiprmd_absent_data_fails_clearly(tmp_path, capsys):
    assert cli.main(["validate", "--dataset", "uiprmd", "--data-root", str(tmp_path)]) == cli.EXIT_UNAVAILABLE
    assert "NOT_FOUND" in capsys.readouterr().err


def test_uiprmd_tree_inventory_and_summary_are_sanitized(tmp_path, capsys):
    synthetic.write_uiprmd_tree(tmp_path / "raw" / "uiprmd", subjects=3, episodes=2, frames=15)
    assert cli.main(["inventory", "--dataset", "uiprmd", "--data-root", str(tmp_path)]) == 0
    local = json.loads((tmp_path / "inventory" / "uiprmd.recordings.json").read_text())
    assert local["is_synthetic"] and len(local["recordings"]) == 12

    out = tmp_path / "summary.json"
    assert (
        cli.main(["publish-summary", "--dataset", "uiprmd", "--data-root", str(tmp_path), "--out", str(out)])
        == 0
    )
    text = out.read_text()
    summary = json.loads(text)
    assert summary["eligible_recordings"] == 12 and summary["eligible_subjects"] == 3
    assert summary["class_counts"] == {"correct": 6, "suboptimal": 6}
    assert summary["channels"]["count"] == 66
    for forbidden in ("s01", "m07_s", "recording_key", "subject_key", "source_path", ".txt"):
        assert forbidden not in text
    printed = capsys.readouterr().out
    assert "s01" not in printed


def test_synthetic_is_flagged_and_cannot_be_published_under_docs(tmp_path, capsys):
    out = tmp_path / "syn.json"
    assert cli.main(["publish-summary", "--dataset", "synthetic", "--out", str(out)]) == 0
    assert json.loads(out.read_text())["development_only"] is True
    docs_out = cli.REPO_DOCS / "experiments" / "should_not_exist.json"
    assert cli.main(["publish-summary", "--dataset", "synthetic", "--out", str(docs_out)]) == cli.EXIT_REFUSED
    assert not docs_out.exists()
    assert "synthetic" in capsys.readouterr().err


def test_uiprmd_make_and_check_folds_and_freeze(tmp_path, capsys):
    raw = synthetic.write_uiprmd_tree(tmp_path / "raw" / "uiprmd", subjects=10, episodes=2, frames=12)
    args = ["--dataset", "uiprmd", "--data-root", str(tmp_path)]
    summary_out = tmp_path / "split_summary.json"
    assert cli.main(["make-folds", *args, "--summary-out", str(summary_out)]) == 0
    manifest = tmp_path / "splits" / "uiprmd_m07_subject5fold_v1.json"
    summary = json.loads(summary_out.read_text())
    assert summary["n_folds"] == 5
    assert all(f["test_subjects"] == 2 and f["test_recordings"] == 8 for f in summary["folds"].values())
    assert cli.main(["check-folds", *args, "--manifest", str(manifest)]) == 0
    assert cli.main(["make-folds", *args]) == 0  # unchanged frozen split is accepted

    # changing the data changes the fingerprint: old split rejected, overwrite refused
    (raw / "Segmented Movements" / "Kinect" / "Positions" / "m07_s01_e01_positions.txt").unlink()
    assert cli.main(["check-folds", *args, "--manifest", str(manifest)]) == cli.EXIT_SPLIT_INVALID
    assert cli.main(["make-folds", *args]) == cli.EXIT_SPLIT_INVALID
    assert "new split_id" in capsys.readouterr().err


def test_too_few_subjects_for_five_folds(tmp_path):
    synthetic.write_uiprmd_tree(tmp_path / "raw" / "uiprmd", subjects=3, episodes=1, frames=12)
    code = cli.main(["make-folds", "--dataset", "uiprmd", "--data-root", str(tmp_path)])
    assert code == cli.EXIT_SPLIT_INVALID
