"""SYNTHETIC archive checks. Never use participant data in tests."""

import stat
from zipfile import ZipFile, ZipInfo

import pytest

from scripts.audit_m07 import extract_m07


@pytest.mark.parametrize("name", ["../outside", "/abs", "C:/abs", "bad\\path", "a:b", "link", "FOLDER"])
def test_reject_unsafe_or_conflicting_members(tmp_path, name):
    with ZipFile(tmp_path / "test.zip", "w") as archive:
        archive.writestr("folder", "")
        item = ZipInfo(name)
        item.filename = name  # Preserve the malicious spelling even on Windows.
        if name == "link":
            item.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(item, "")
    with ZipFile(tmp_path / "test.zip") as archive, pytest.raises(ValueError, match="unsafe"):
        extract_m07(archive, "Segmented Movements", tmp_path)


def test_require_complete_condition_and_extract_only_positions(tmp_path):
    folder = "Incorrect Segmented Movements"
    prefix = f"{folder}/Kinect/Positions/"
    path = tmp_path / "test.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr(f"{folder}/Vicon/Positions/ignored.txt", "")
        for s in range(1, 11):
            for e in range(1, 11):
                name = f"{prefix}m07_s{s:02}_e{e:02}_positions_inc.txt"
                if (s, e) == (10, 10):
                    missing = name
                else:
                    archive.writestr(name, "SYNTHETIC")
    with ZipFile(path) as archive, pytest.raises(ValueError, match="missing"):
        extract_m07(archive, folder, tmp_path)
    assert not (tmp_path / folder).exists()
    with ZipFile(path, "a") as archive:
        archive.writestr(missing, "SYNTHETIC")
    with ZipFile(path) as archive:
        extract_m07(archive, folder, tmp_path)
        assert len(list(tmp_path.rglob("*.txt"))) == 100
        with pytest.raises(FileExistsError):
            extract_m07(archive, folder, tmp_path)
    with ZipFile(path, "a") as archive:
        archive.writestr(missing.replace("_inc", ""), "SYNTHETIC")
    with ZipFile(path) as archive, pytest.raises(ValueError, match="condition"):
        extract_m07(archive, folder, tmp_path)


def test_audit_tree_cannot_be_relabelled_by_synthetic_marker(tmp_path):
    from datasets.base import DatasetUnavailableError
    from datasets.registry import get_task, load_and_validate, load_config
    from datasets.uiprmd import AUDIT_VERSION

    base = tmp_path / "raw" / "uiprmd"
    (base / AUDIT_VERSION).mkdir(parents=True)
    (base / AUDIT_VERSION / "mock.txt").write_text("SYNTHETIC")
    (base / "SYNTHETIC").touch()
    with pytest.raises(DatasetUnavailableError, match="ACCESS_PENDING"):
        load_and_validate(get_task("uiprmd", load_config()), tmp_path)


def test_unverified_archives_never_install_a_subset(tmp_path, monkeypatch):
    from scripts import audit_m07

    monkeypatch.setenv("REHAVERSE_ML_DATA_ROOT", str(tmp_path))
    base = tmp_path / "raw" / "uiprmd"
    base.mkdir(parents=True)
    (base / "Segmented Movements.zip").write_bytes(b"SYNTHETIC corrupt archive")
    with pytest.raises(ValueError, match="digest"):
        audit_m07.main()
    assert not (base / audit_m07.AUDIT_VERSION).exists()
