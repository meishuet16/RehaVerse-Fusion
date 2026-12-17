"""Export synthetic P3/P4 producer results for the frontend contract tests.

Run with the backend environment from any directory. These are test inputs only.
"""

import argparse
import json
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))
OUTPUT = ROOT / "frontend/tests/fixtures/p4-shared-producer.json"


def render() -> str:
    # Reuse the same actual producer exercised by the shared contract tests.
    producer = runpy.run_path(str(ROOT / "tests/contracts/test_shared_contract_v1.py"))
    cases = []
    for exercise in producer["ExerciseId"]:
        view = producer["AnalysisView"].model_validate(producer["shared_view"](exercise))
        cases.append({"data": view.model_dump(mode="json"), "request_id": None})
    return (
        json.dumps({"provenance": "SYNTHETIC_P3_P4_PRODUCER", "cases": cases}, separators=(",", ":")) + "\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = render()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != content:
            print("P4 producer fixture is stale.")
            return 1
        print("P4 producer fixture is current.")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(content, encoding="utf-8", newline="\n")
        print("Wrote", OUTPUT.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
