"""Validate the Phase C snapshot and optionally create its local training record."""

import argparse
import json
import sys
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.data_workspace import data_root, sha256_file
from datasets.registry import get_task, load_and_validate, load_config
from datasets.uiprmd import AUDIT_VERSION
from scripts.audit_m07 import ARCHIVES

DOCUMENT = "docs/experiments/p2/phase_c_readiness.json"
PERMISSION = "m07-pddl-raw-v1"


def verify(root):
    spec = json.loads((Path(__file__).resolve().parents[2] / DOCUMENT).read_text(encoding="utf-8"))[
        "UIPRMD_M07_BINARY"
    ]
    result = load_and_validate(get_task("uiprmd", load_config()), root)
    if (
        spec["state"] != "READY"
        or spec["version"] != AUDIT_VERSION
        or result.is_synthetic
        or result.fingerprint != spec["dataset_fingerprint"]
        or len(result.accepted) != spec["recordings"]
    ):
        raise ValueError("snapshot mismatch")
    base = root / "raw/uiprmd"
    for folder, digest in ARCHIVES.items():
        path = base / f"{folder}.zip"
        if path.is_symlink() or sha256_file(path) != digest or digest != spec["archive_sha256"][path.name]:
            raise ValueError("archive mismatch")
        with ZipFile(path) as z:
            names = [n for n in z.namelist() if n.startswith(f"{folder}/Kinect/Positions/m07_")]
            if len(names) != 100 or any(z.read(n) != (base / AUDIT_VERSION / n).read_bytes() for n in names):
                raise ValueError("extraction mismatch")
    return {
        "permission_id": PERMISSION,
        "dataset": "UIPRMD",
        "status": "GRANTED",
        "schema_verified": True,
        "dataset_version": AUDIT_VERSION,
        "dataset_fingerprint": result.fingerprint,
        "evidence": DOCUMENT,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--init-local-record", action="store_true", help="first setup only, never overwrite")
    args = parser.parse_args()
    root = data_root()
    record = verify(root)
    if args.init_local_record:
        with (root / "training_permissions.json").open("x", encoding="utf-8") as f:
            json.dump({"records": [record]}, f, indent=2)
    print("Raw m07 snapshot verified for offline A5 only", record["dataset_fingerprint"])
