"""Generate deterministic, clearly labelled SYNTHETIC fixtures.

These reproduce the angle sequences described in the submitted proposal,
Appendix B (feasibility validation plan). They are logic-check inputs only and
are not participant recordings or measured data.

Usage::

    python scripts/generate_synthetic_fixtures.py          # (re)write fixtures + manifest
    python scripts/generate_synthetic_fixtures.py --check  # verify files match the generator
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "fixtures" / "synthetic"
SAMPLING_HZ = 30
GENERATOR = "scripts/generate_synthetic_fixtures.py"


def _t_ms(count: int) -> list[float]:
    return [round(i * 1000 / SAMPLING_HZ, 3) for i in range(count)]


def reference_angles() -> list[float]:
    up = [float(a) for a in range(0, 91, 3)]  # 0, 3, ..., 90 (31 samples)
    return up + up[-2::-1]  # back down to 0 -> 61 samples


def paused_angles() -> list[float]:
    ref = reference_angles()
    index = ref.index(45.0)
    return ref[: index + 1] + [45.0] * 45 + ref[index + 1 :]  # 106 samples


def _fixture(fixture_id: str, description: str, angles: list[float]) -> dict[str, object]:
    return {
        "fixture_id": fixture_id,
        "kind": "SYNTHETIC",
        "level": "ANGLE_SEQUENCE",
        "description": description,
        "provenance": "Generated deterministically; proposal Appendix B. Not a participant recording.",
        "generator": GENERATOR,
        "sampling_hz": SAMPLING_HZ,
        "unit": "degree",
        "t_ms": _t_ms(len(angles)),
        "angles_deg": angles,
    }


def build() -> dict[str, dict[str, object]]:
    return {
        "angle_reference_61.json": _fixture(
            "angle_reference_61",
            "Reference-like movement: 0 to 90 degrees and back in 3-degree steps, 61 samples at 30 Hz.",
            reference_angles(),
        ),
        "angle_paused_106.json": _fixture(
            "angle_paused_106",
            "Paused attempt: reference with the 45-degree sample repeated 45 extra times (106 samples). "
            "Longest interior hold = (46 - 1) / 30 s = 1.5 s.",
            paused_angles(),
        ),
    }


def render(data: object) -> str:
    return json.dumps(data, indent=2) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    files = {name: render(content) for name, content in build().items()}
    manifest = {
        "kind": "SYNTHETIC",
        "generator": GENERATOR,
        "files": {name: hashlib.sha256(text.encode("utf-8")).hexdigest() for name, text in files.items()},
    }
    files["manifest.json"] = render(manifest)

    if args.check:
        stale = [
            n for n, t in files.items() if not (OUT_DIR / n).exists() or (OUT_DIR / n).read_text("utf-8") != t
        ]
        if stale:
            print("Stale fixtures: " + ", ".join(stale))
            return 1
        print("Synthetic fixtures are up to date.")
        return 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (OUT_DIR / name).write_text(text, encoding="utf-8", newline="\n")
        print(f"Wrote fixtures/synthetic/{name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
