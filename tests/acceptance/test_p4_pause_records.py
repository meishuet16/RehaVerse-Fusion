"""Synthetic checks of the A4 record evaluator, not A4 acceptance."""

import hashlib
import json
import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
evaluate = runpy.run_path(str(Path(__file__).with_name("evaluate_p4_pause.py")))["evaluate"]


def records(tmp_path):
    source = json.loads((ROOT / "fixtures/synthetic/angle_paused_106.json").read_text(encoding="utf-8"))
    data = {
        "provenance": "SYNTHETIC",
        "reference_excursions_deg": [90],
        "samples": [
            {"frame_id": i, "t_ms": t, "angles_deg": [angle], "continuous_from_previous": True}
            for i, (t, angle) in enumerate(zip(source["t_ms"], source["angles_deg"], strict=True))
        ],
    }
    input_path = tmp_path / "angles.json"
    input_path.write_text(json.dumps(data), encoding="utf-8")
    annotation = {
        "input_sha256": hashlib.sha256(input_path.read_bytes()).hexdigest(),
        "time_base": "ORIGINAL_MS",
        "locked_at": "2020-01-01T00:00:00Z",
        "annotator_code": "synthetic-test",
        "protocol_reference": "Appendix B synthetic specification",
        "independent_of_detector": True,
        "uncertainty_ms": 10,
        "start_ms": 500,
        "end_ms": 2000,
    }
    annotation_path = tmp_path / "annotation.json"
    annotation_path.write_text(json.dumps(annotation), encoding="utf-8")
    return input_path, annotation_path, annotation


def test_synthetic_annotation_evaluation(tmp_path):
    input_path, annotation_path, _ = records(tmp_path)
    result = evaluate(input_path, annotation_path)
    assert result["provenance"] == "SYNTHETIC"
    assert result["measured_ms"] == 1500 and result["absolute_error_ms"] == 0
    assert result["a4_window_pass"] is True
    assert result["annotation_uncertainty_ms"] == 10


@pytest.mark.parametrize(
    "change",
    [{"input_sha256": "wrong"}, {"independent_of_detector": False}, {"time_base": "ALIGNED"}, {"end_ms": -1}],
)
def test_reject_unbound_or_invalid_annotation(tmp_path, change):
    input_path, annotation_path, annotation = records(tmp_path)
    annotation_path.write_text(json.dumps({**annotation, **change}), encoding="utf-8")
    with pytest.raises(ValueError):
        evaluate(input_path, annotation_path)
