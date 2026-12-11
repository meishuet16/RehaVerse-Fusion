"""Export the shared contract JSON Schema from the backend Pydantic models.

Usage (from the repository root, with the backend virtual environment active)::

    python scripts/export_contract_schemas.py          # write the schema
    python scripts/export_contract_schemas.py --check  # fail if the file is stale
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.contracts import build_json_schema  # noqa: E402

OUTPUT = ROOT / "contracts" / "jsonschema" / "v1" / "contracts.schema.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the exported file is current")
    args = parser.parse_args()

    rendered = json.dumps(build_json_schema(), indent=2, sort_keys=True) + "\n"
    if args.check:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current != rendered:
            print(f"Schema is stale: {OUTPUT.relative_to(ROOT)}. Re-run without --check.")
            return 1
        print("Contract schema is up to date.")
        return 0

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
