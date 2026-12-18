"""Audit the pinned Zenodo UI-PRMD v1 release locally, without enabling training."""

from __future__ import annotations

import json
import stat
import sys
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.data_workspace import data_root, raw_dir, sha256_file
from datasets.inventory import local_inventory
from datasets.registry import get_task, load_config
from datasets.uiprmd import AUDIT_VERSION, UIPRMDAdapter
from datasets.validation import validate_dataset

ARCHIVES = {
    "Segmented Movements": "37478419e5bd6cdb814a94d1ec0fa0b2dfa6497cae03d25e1c2fbc51c676d721",
    "Incorrect Segmented Movements": "d886f76e5096e934f7200a9307a2ad29327ab396a3728439f8e9bcd4717ac154",
}


def extract_m07(archive: ZipFile, folder: str, target: Path) -> None:
    """Only write generated relative names from the complete v1 episode grid."""
    suffix = "_inc" if folder.startswith("Incorrect") else ""
    prefix = f"{folder}/Kinect/Positions/"
    expected = {
        f"{prefix}m07_s{s:02}_e{e:02}_positions{suffix}.txt" for s in range(1, 11) for e in range(1, 11)
    }
    seen = set()
    selected = set()
    for entry in archive.infolist():
        name = entry.filename
        path = PureWindowsPath(name)
        mode = stat.S_IFMT(entry.external_attr >> 16)
        if (
            entry.orig_filename != name
            or path.anchor
            or ".." in path.parts
            or "\\" in name
            or ":" in name
            or mode not in (0, stat.S_IFREG, stat.S_IFDIR)
            or path in seen
        ):
            raise ValueError("unsafe or conflicting ZIP member")
        seen.add(path)
        if name.startswith(prefix + "m07"):
            selected.add(name)
    if selected != expected:
        raise ValueError("missing or unexpected m07 episodes or condition")
    if archive.testzip() is not None:
        raise ValueError("archive CRC failure")
    dest = target / folder
    dest.mkdir()
    (dest / "Kinect" / "Positions").mkdir(parents=True)
    for name in sorted(expected):
        with (target / name).open("xb") as output:
            output.write(archive.read(name))


def main() -> None:
    root = data_root()
    source = raw_dir("uiprmd", root)
    dest = source / AUDIT_VERSION
    if dest.exists() or dest.is_symlink() or (source / "SYNTHETIC").exists():
        raise ValueError("use a clean real data workspace without an existing audit")
    with TemporaryDirectory(dir=root) as tmp:
        staging = Path(tmp)
        subset = raw_dir("uiprmd", staging)
        subset.mkdir(parents=True)
        for folder, digest in ARCHIVES.items():
            path = source / f"{folder}.zip"
            if path.is_symlink() or sha256_file(path) != digest:
                raise ValueError("unexpected archive digest")
            with ZipFile(path) as archive:
                extract_m07(archive, folder, subset)
        # Audit only the verified staging tree. Never register it for training or split generation.
        task = get_task("uiprmd", load_config())
        loaded = UIPRMDAdapter(AUDIT_VERSION).load(staging)
        result = validate_dataset(loaded.recordings, task.spec, loaded.failures)
        if result.n_candidates != 200 or loaded.ignored_files or result.is_synthetic:
            raise ValueError("unexpected release coverage")
        with (subset / "inventory.json").open("x", encoding="utf-8") as out:
            json.dump(local_inventory(result), out, indent=2)
        subset.rename(dest)
        print("Raw schema audit only. Geometry and training remain gated.")
        print(len(result.accepted), result.counts_by_reason(), result.fingerprint)


if __name__ == "__main__":
    main()
