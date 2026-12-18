"""Evaluate a locally approved angle file against a previously locked annotation.

Reads original-time samples only. Prints aggregate results without samples or names.
"""

import argparse
import hashlib
import json
import math
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.replay.angle_inputs import AngleSample  # noqa: E402
from app.replay.angle_pause import measure_angle_holds  # noqa: E402


def evaluate(input_path: Path, annotation_path: Path) -> dict:
    raw = input_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    data = json.loads(raw)
    annotation = json.loads(annotation_path.read_text(encoding="utf-8"))
    if data["provenance"] not in ("SYNTHETIC", "APPROVED_LOCAL"):
        raise ValueError("Input provenance must be synthetic or approved local")
    if annotation["input_sha256"] != digest or annotation["time_base"] != "ORIGINAL_MS":
        raise ValueError("Annotation must bind the exact original-time input")
    if annotation["independent_of_detector"] is not True or not annotation["protocol_reference"]:
        raise ValueError("An independent annotation and protocol reference are required")
    locked = datetime.fromisoformat(annotation["locked_at"].replace("Z", "+00:00"))
    if locked.tzinfo is None or locked > datetime.now(UTC) or not annotation["annotator_code"]:
        raise ValueError("A timezone-aware lock time and pseudonymous annotator code are required")
    uncertainty = annotation.get("uncertainty_ms")
    if uncertainty is not None and (
        type(uncertainty) not in (int, float) or not math.isfinite(uncertainty) or uncertainty < 0
    ):
        raise ValueError("Annotation uncertainty must be nonnegative or unavailable")
    start, end = annotation["start_ms"], annotation["end_ms"]
    if (start is None) != (end is None) or (
        start is not None
        and (
            type(start) not in (int, float)
            or type(end) not in (int, float)
            or not math.isfinite(start)
            or not math.isfinite(end)
            or not 0 <= start <= end
        )
    ):
        raise ValueError("Invalid annotated interval")
    samples = tuple(
        AngleSample(
            row["frame_id"],
            row["t_ms"],
            tuple(row["angles_deg"]) if row["angles_deg"] is not None else None,
            row["continuous_from_previous"],
        )
        for row in data["samples"]
    )
    if not samples or (start is not None and (start < samples[0].t_ms or end > samples[-1].t_ms)):
        raise ValueError("Annotation lies outside the original timeline")
    result = measure_angle_holds(samples, tuple(data["reference_excursions_deg"]))
    expected = 0 if start is None else end - start
    error = None if result.duration_ms is None else result.duration_ms - expected
    return {
        "provenance": data["provenance"],
        "input_sha256": digest,
        "annotation_locked_at": annotation["locked_at"],
        "annotation_uncertainty_ms": uncertainty,
        "algorithm_version": result.algorithm_version,
        "config_version": result.config.config_version,
        "status": result.status,
        "reason": result.reason,
        "annotated_ms": expected,
        "measured_ms": result.duration_ms,
        "signed_error_ms": error,
        "absolute_error_ms": None if error is None else abs(error),
        "a4_window_pass": (1000 <= result.duration_ms <= 2000)
        if expected == 1500 and result.duration_ms is not None
        else None,
        "evaluated_at": datetime.now(UTC).isoformat(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("annotation", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(evaluate(args.input, args.annotation), indent=2))
    except (KeyError, TypeError, ValueError, OSError):
        print("Invalid input or annotation. Check the local protocol and file binding.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
