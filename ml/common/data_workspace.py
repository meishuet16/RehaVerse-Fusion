"""Local data workspace for offline benchmarks (P2).

Resolves where restricted datasets live on this machine and fingerprints what is
there. Standard library only, so it runs in the lightweight CI environment.

The data root defaults to ``ml/data`` (git-ignored) and can be overridden with
the ``REHAVERSE_ML_DATA_ROOT`` environment variable or an explicit argument, so
no machine-specific path is ever hardcoded or committed.

Inventories record per-file SHA-256 checksums and relative paths. File names
can carry participant identifiers, so inventories are written under the ignored
data root and must never be published; only archive-level names, sizes and
checksums go into ``docs/experiments/p2/DATA_ACCESS_AND_PROVENANCE.md``.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

ENV_VAR = "REHAVERSE_ML_DATA_ROOT"
ML_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_ROOT = ML_ROOT / "data"

# One local root per dataset; each task reads only its own root.
DATASETS = {
    "kimore": "KIMORE_CTS_REGRESSION",
    "uiprmd": "UIPRMD_M07_BINARY",
}


class DataWorkspaceError(ValueError):
    """Raised for an unknown dataset or a missing / empty raw directory."""


def data_root(override: str | os.PathLike[str] | None = None) -> Path:
    """Return the data root: explicit override, then the env var, then ``ml/data``."""
    if override is not None:
        return Path(override).expanduser().resolve()
    env = os.environ.get(ENV_VAR)
    if env:
        return Path(env).expanduser().resolve()
    return DEFAULT_DATA_ROOT


def raw_dir(dataset: str, root: Path | None = None) -> Path:
    if dataset not in DATASETS:
        raise DataWorkspaceError(f"unknown dataset {dataset!r}; expected one of {sorted(DATASETS)}")
    return (root or data_root()) / "raw" / dataset


def inventory_path(dataset: str, root: Path | None = None) -> Path:
    raw_dir(dataset, root)  # validates the dataset name
    return (root or data_root()) / "inventory" / f"{dataset}.json"


def sha256_file(path: Path, chunk_size: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class FileEntry:
    path: str  # POSIX path relative to the dataset's raw directory
    size: int
    sha256: str


def build_inventory(dataset: str, root: Path | None = None) -> dict:
    """Fingerprint every file under ``raw/<dataset>``. Deterministic order."""
    base = raw_dir(dataset, root)
    if not base.is_dir():
        raise DataWorkspaceError(f"raw directory does not exist: {base}")
    files = sorted(p for p in base.rglob("*") if p.is_file())
    if not files:
        raise DataWorkspaceError(f"raw directory is empty: {base}")
    entries = [
        FileEntry(path=p.relative_to(base).as_posix(), size=p.stat().st_size, sha256=sha256_file(p))
        for p in files
    ]
    return {
        "dataset": dataset,
        "task_id": DATASETS[dataset],
        "created_utc": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "file_count": len(entries),
        "total_bytes": sum(e.size for e in entries),
        "files": [asdict(e) for e in entries],
    }


def write_inventory(dataset: str, root: Path | None = None) -> Path:
    inventory = build_inventory(dataset, root)
    out = inventory_path(dataset, root)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
    return out
