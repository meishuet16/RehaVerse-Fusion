"""Reproduce synthetic Appendix B with real P4 calls; run from backend directory."""

import json
from pathlib import Path

from app.replay.angle_dtw import align_angles
from app.replay.angle_inputs import AngleSample
from app.replay.angle_pause import measure_angle_holds


def main() -> None:
    root = Path(__file__).resolve().parents[3] / "fixtures/synthetic"
    sequences = []
    for name in ("angle_reference_61.json", "angle_paused_106.json"):
        data = json.loads((root / name).read_text(encoding="utf-8"))
        sequences.append(
            tuple(
                AngleSample(i, t, (a,))
                for i, (t, a) in enumerate(zip(data["t_ms"], data["angles_deg"], strict=True))
            )
        )
    reference, paused = sequences
    result = align_angles(reference, paused)
    pause = measure_angle_holds(paused, (81,))
    # Annotation is a fixed fixture input, not inferred from the detector result.
    annotation_ms = 1500
    print(
        json.dumps(
            {
                "provenance": "SYNTHETIC_APPENDIX_B_NOT_CAMERA_VALIDATION",
                "annotation_source": "proposal Appendix B, ascending 45 degree hold 500..2000 ms",
                "reference_samples": len(reference),
                "attempt_samples": len(paused),
                "reference_duration_ms": reference[-1].t_ms,
                "attempt_duration_ms": paused[-1].t_ms,
                "raw_cost_deg": result.raw_cost_deg,
                "mean_path_cost_deg": result.mean_path_cost_deg,
                "path_length": len(result.frame_pairs),
                "path": result.frame_pairs,
                "pause_ms": pause.longest_ms,
                "annotation_ms": annotation_ms,
                "signed_error_ms": None if pause.longest_ms is None else pause.longest_ms - annotation_ms,
                "algorithm": result.algorithm_version,
                "pause_algorithm": pause.algorithm_version,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
