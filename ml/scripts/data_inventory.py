"""Fingerprint a locally stored dataset into the ignored inventory folder.

Run from ``ml/``::

    python scripts/data_inventory.py --dataset kimore
    python scripts/data_inventory.py --dataset uiprmd --data-root D:/research-data

Prints only aggregate counts. Per-file paths stay in the ignored inventory JSON,
because file names may contain participant identifiers.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.data_workspace import DATASETS, DataWorkspaceError, data_root, write_inventory


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", required=True, choices=sorted(DATASETS))
    parser.add_argument("--data-root", help="overrides REHAVERSE_ML_DATA_ROOT and the ml/data default")
    args = parser.parse_args(argv)

    root = data_root(args.data_root)
    try:
        out = write_inventory(args.dataset, root)
    except DataWorkspaceError as exc:
        print(f"inventory not written: {exc}", file=sys.stderr)
        return 2
    import json

    inventory = json.loads(out.read_text(encoding="utf-8"))
    print(f"{args.dataset}: {inventory['file_count']} files, {inventory['total_bytes']} bytes")
    print(f"inventory written to {out} (local only; do not commit)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
