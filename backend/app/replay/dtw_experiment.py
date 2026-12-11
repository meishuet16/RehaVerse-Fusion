"""DTW-only synthetic reproduction and local timing; no pause/camera/ML inference.

Run from backend: python -m app.replay.dtw_experiment --repeats 5
"""

import argparse
import hashlib
import json
import platform
from dataclasses import asdict
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from app.replay.angle_dtw import DtwConfig
from app.replay.angle_inputs import AngleSample
from app.replay.angle_track import AngleTrack
from app.replay.track_alignment import align_tracks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if not 1 <= args.repeats <= 100:
        parser.error("repeats must be between 1 and 100")
    root = Path(__file__).resolve().parents[3]
    tracks = []
    hashes = {}
    for name in ("angle_reference_61.json", "angle_paused_106.json"):
        path = root / "fixtures/synthetic" / name
        content = path.read_bytes().replace(b"\r\n", b"\n")
        hashes[name] = hashlib.sha256(content).hexdigest()
        data = json.loads(content)
        if data["kind"] != "SYNTHETIC" or data["level"] != "ANGLE_SEQUENCE":
            raise ValueError("expected synthetic angle fixture")
        samples = tuple(
            AngleSample(i, t, (angle,))
            for i, (t, angle) in enumerate(zip(data["t_ms"], data["angles_deg"], strict=True))
        )
        tracks.append(
            AngleTrack(
                samples, ("LEFT",), "FORWARD_ARM_RAISE", "synthetic-angle-v1", "synthetic-no-landmarks"
            )
        )
    config = DtwConfig()
    self_result = align_tracks(tracks[0], tracks[0], config)
    timings = []
    for _ in range(args.repeats):
        start = perf_counter_ns()
        result = align_tracks(tracks[0], tracks[1], config)
        timings.append((perf_counter_ns() - start) / 1_000_000)
    sources = ("angle_dtw.py", "angle_inputs.py", "angle_track.py", "track_alignment.py", "dtw_experiment.py")
    print(
        json.dumps(
            {
                "provenance": "SYNTHETIC_ANGLE_DTW_ONLY_NOT_CAMERA_OR_CLINICAL_VALIDATION",
                "command": f"python -m app.replay.dtw_experiment --repeats {args.repeats}",
                "python": platform.python_version(),
                "platform": platform.platform(),
                "fixture_sha256_lf": hashes,
                "source_sha256": {
                    name: hashlib.sha256((Path(__file__).parent / name).read_bytes()).hexdigest()
                    for name in sources
                },
                "algorithm_version": result.algorithm_version,
                "config": asdict(config),
                "reference_samples": len(tracks[0].samples),
                "attempt_samples": len(tracks[1].samples),
                "self_raw_cost_deg": self_result.raw_cost_deg,
                "self_mean_path_cost_deg": self_result.mean_path_cost_deg,
                "raw_cost_deg": result.raw_cost_deg,
                "mean_path_cost_deg": result.mean_path_cost_deg,
                "path_length": len(result.frame_pairs),
                "path": result.frame_pairs,
                "reference_duration_ms": tracks[0].samples[-1].t_ms,
                "attempt_duration_ms": tracks[1].samples[-1].t_ms,
                "local_elapsed_ms": timings,
                "median_elapsed_ms": median(timings),
                "timing_limitations": (
                    "Single local process; includes selection/validation; not real-time capture latency."
                ),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
