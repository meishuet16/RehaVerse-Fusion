"""Original-time pause evidence on synthetic inputs, never clinical validation.

Run from backend: python -m app.replay.pause_experiment
"""

import hashlib
import json
import platform
from dataclasses import asdict
from pathlib import Path

from app.replay.angle_dtw import align_angles
from app.replay.angle_inputs import AngleSample
from app.replay.angle_pause import AnglePause, measure_angle_holds

# Prior annotations from proposal Appendix B; defined before detector invocation.
ANNOTATION = {"start_ms": 500, "end_ms": 2000, "duration_ms": 1500, "reference_hold_ms": 0}


def result_json(result: AnglePause) -> dict:
    return {
        "status": result.status,
        "duration_ms": result.duration_ms,
        "reason_codes": result.reason_codes,
        "algorithm_version": result.algorithm_version,
        "config": asdict(result.config),
        "intervals": [
            asdict(interval) | {"duration_ms": interval.duration_ms} for interval in result.intervals
        ],
        "intervals_are_partial_diagnostics": result.status != "MEASURED",
    }


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    sequences = []
    hashes = {}
    for name in ("angle_reference_61.json", "angle_paused_106.json"):
        content = (root / "fixtures/synthetic" / name).read_bytes().replace(b"\r\n", b"\n")
        hashes[name] = hashlib.sha256(content).hexdigest()
        data = json.loads(content)
        if data["kind"] != "SYNTHETIC":
            raise ValueError("only synthetic fixture data permitted in this experiment")
        sequences.append(
            tuple(
                AngleSample(i, t, (a,))
                for i, (t, a) in enumerate(zip(data["t_ms"], data["angles_deg"], strict=True))
            )
        )
    reference, paused = sequences
    measured_ref = measure_angle_holds(reference, (81,))
    measured = measure_angle_holds(paused, (81,))
    dtw = align_angles(reference, paused)
    sensitivity = {}
    cases = {
        "slow_smooth_at_5_deg_s": [(0, 0), (100, 30), (300, 31), (500, 32), (700, 33), (800, 90), (900, 0)],
        "small_jitter": list(enumerate([0, 15, 45, 45.2, 45, 45.2, 45, 75, 90, 45, 0])),
        "larger_jitter": list(enumerate([0, 15, 45, 46, 45, 46, 45, 75, 90, 45, 0])),
    }
    for name, values in cases.items():
        samples = tuple(
            AngleSample(i, t if name.startswith("slow") else t * 100, (angle,))
            for i, (t, angle) in enumerate(values)
        )
        sensitivity[name] = result_json(measure_angle_holds(samples, (90,)))
    source_files = (
        "angle_pause.py",
        "angle_inputs.py",
        "track_pause.py",
        "angle_dtw.py",
        "pause_experiment.py",
    )
    signed_error = None if measured.duration_ms is None else measured.duration_ms - ANNOTATION["duration_ms"]
    print(
        json.dumps(
            {
                "provenance": "SYNTHETIC_LOGIC_ONLY_NOT_CAMERA_OR_CLINICAL_VALIDATION",
                "command": "python -m app.replay.pause_experiment",
                "python": platform.python_version(),
                "platform": platform.platform(),
                "annotation": ANNOTATION,
                "annotation_provenance": (
                    "Fixed before detector execution from proposal Appendix B, not human camera annotation"
                ),
                "fixture_sha256_lf": hashes,
                "source_sha256": {
                    name: hashlib.sha256((Path(__file__).parent / name).read_bytes()).hexdigest()
                    for name in source_files
                },
                "reference": result_json(measured_ref),
                "paused_attempt": result_json(measured),
                "signed_error_ms": signed_error,
                "absolute_error_ms": None if signed_error is None else abs(signed_error),
                "synthetic_1000_to_2000_ms_window": measured.duration_ms is not None
                and 1000 <= measured.duration_ms <= 2000,
                "dtw_raw_cost_deg": dtw.raw_cost_deg,
                "sensitivity_cases": sensitivity,
                "sensitivity_limitations": (
                    "Slow smooth motion can be labelled a hold; noise can suppress holds. "
                    "No tuning or calibration performed."
                ),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
