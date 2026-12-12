"""Data workspace tests: synthetic files in a temporary root only."""

from __future__ import annotations

import hashlib
import json

import pytest

from common import data_workspace as dw


def test_data_root_precedence(tmp_path, monkeypatch):
    monkeypatch.delenv(dw.ENV_VAR, raising=False)
    assert dw.data_root() == dw.DEFAULT_DATA_ROOT
    monkeypatch.setenv(dw.ENV_VAR, str(tmp_path / "env"))
    assert dw.data_root() == (tmp_path / "env").resolve()
    assert dw.data_root(tmp_path / "explicit") == (tmp_path / "explicit").resolve()


def test_default_root_is_inside_ml_data():
    assert dw.DEFAULT_DATA_ROOT.name == "data"
    assert dw.DEFAULT_DATA_ROOT.parent == dw.ML_ROOT


def test_each_dataset_has_separate_root_and_task(tmp_path):
    assert dw.raw_dir("kimore", tmp_path) != dw.raw_dir("uiprmd", tmp_path)
    assert dw.DATASETS == {"kimore": "KIMORE_CTS_REGRESSION", "uiprmd": "UIPRMD_M07_BINARY"}


def test_unknown_dataset_rejected(tmp_path):
    with pytest.raises(dw.DataWorkspaceError):
        dw.raw_dir("mmfit", tmp_path)


def test_missing_and_empty_raw_dir_rejected(tmp_path):
    with pytest.raises(dw.DataWorkspaceError, match="does not exist"):
        dw.build_inventory("kimore", tmp_path)
    dw.raw_dir("kimore", tmp_path).mkdir(parents=True)
    with pytest.raises(dw.DataWorkspaceError, match="empty"):
        dw.build_inventory("kimore", tmp_path)


def test_inventory_checksums_and_order(tmp_path):
    base = dw.raw_dir("uiprmd", tmp_path)
    (base / "b").mkdir(parents=True)
    (base / "b" / "two.txt").write_bytes(b"synthetic-2")
    (base / "a.txt").write_bytes(b"synthetic-1")

    out = dw.write_inventory("uiprmd", tmp_path)
    assert out == tmp_path / "inventory" / "uiprmd.json"
    inventory = json.loads(out.read_text(encoding="utf-8"))

    assert inventory["task_id"] == "UIPRMD_M07_BINARY"
    assert inventory["file_count"] == 2
    assert inventory["total_bytes"] == len(b"synthetic-1") + len(b"synthetic-2")
    assert [f["path"] for f in inventory["files"]] == ["a.txt", "b/two.txt"]
    assert inventory["files"][0]["sha256"] == hashlib.sha256(b"synthetic-1").hexdigest()
