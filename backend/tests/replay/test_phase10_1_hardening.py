"""P4-private synthetic gap and endpoint regressions; no camera/C0 evidence."""

import json
from dataclasses import replace

import pytest

from app.replay.angle_dtw import DtwConfig, align_angles
from app.replay.angle_inputs import AngleSample
from app.replay.angle_pause import PauseConfig, measure_angle_holds
from app.replay.angle_track import AngleTrack
from app.replay.candidate_adapter import evaluate_angle_candidate
from app.replay.track_alignment import align_tracks

from .helpers import ROOT, load_synthetic_angles
from .test_phase04_candidate import inputs


def track(samples):
    return AngleTrack(tuple(samples), ("LEFT", "RIGHT"), "FORWARD_ARM_RAISE", "synthetic", "synthetic")


def samples(times, *, missing=(), discontinuous=()):
    return tuple(
        AngleSample(i, t, None if i in missing else (angle, angle), i not in discontinuous)
        for i, (t, angle) in enumerate(zip(times, (0, 45, 45, 90), strict=True))
    )


def producer_cases():
    """Export actual backend results plus test-only display facts for TS consumer."""
    cases = {
        "endpoints": samples((0, 100, 200, 300), missing=(0, 3)),
        "interior": samples((0, 100, 200, 300), missing=(1,)),
        "timestamp_gap": samples((0, 100, 1600, 1700)),
        "dense_downsample": tuple(AngleSample(i * 7, i * 100, (45, 45)) for i in range(31)),
    }
    output = {}
    for name, source in cases.items():
        result = align_tracks(
            track(source), track(source), DtwConfig(missing_policy="exclude", max_selected_samples=3)
        )
        output[name] = {
            "frames": [
                {
                    "frameId": s.frame_id,
                    "tMs": s.t_ms,
                    "usable": s.angles_deg is not None,
                    "continuousFromPrevious": s.continuous_from_previous,
                    "points": [],
                }
                for s in source
            ],
            "path": {"algorithmVersion": result.algorithm_version, "pairs": result.frame_pairs},
            "coverage": result.coverage_status,
            "excluded": result.excluded_reference_ids,
            "gaps": result.reference_gap_before_ids,
            "rawCost": result.raw_cost_deg,
        }
    return output


def test_review_reproduction_rejects_timestamp_gap_despite_true_flags():
    source = samples((0, 100, 1600, 1700))
    assert measure_angle_holds(source, (90, 90)).reason == "DISCONTINUOUS_OBSERVATIONS"
    for call in (lambda: align_angles(source, source), lambda: align_tracks(track(source), track(source))):
        with pytest.raises(ValueError, match="discontinuous"):
            call()
    partial = align_angles(source, source, DtwConfig(missing_policy="exclude"))
    assert partial.raw_cost_deg == 0  # Cost does not establish observation completeness.
    assert partial.coverage_status == "PARTIAL"
    assert partial.reference_gap_before_ids == partial.attempt_gap_before_ids == (2,)
    assert tuple(s.t_ms for s in source) == (0, 100, 1600, 1700)


def test_committed_producer_consumer_cases_match_actual_backend_outputs():
    stored = json.loads((ROOT / "docs/replay/evidence/P4_PHASE10_1_PRODUCER_CASES.json").read_text())
    assert stored["provenance"] == "SYNTHETIC_TEST_ONLY_NO_GEOMETRY_OR_C0_APPROVAL"
    assert stored["cases"] == json.loads(json.dumps(producer_cases()))


@pytest.mark.parametrize("gap,partial", [(250, False), (250.001, True)])
def test_exact_gap_boundary_shared_by_pause_and_alignment(gap, partial):
    source = samples((0, 100, 100 + gap, 200 + gap))
    result = align_tracks(track(source), track(source), DtwConfig(missing_policy="exclude"))
    assert result.coverage_status == ("PARTIAL" if partial else "FULLY_OBSERVED")
    assert result.reference_gap_before_ids == ((2,) if partial else ())
    assert measure_angle_holds(source, (90, 90)).status == ("UNAVAILABLE" if partial else "MEASURED")


def test_custom_gap_and_explicit_discontinuity_are_not_missing_id_inference():
    source = samples((0, 100, 400, 500))
    result = align_angles(source, source, DtwConfig(max_observation_gap_ms=300))
    assert result.coverage_status == "FULLY_OBSERVED"
    assert measure_angle_holds(source, (90, 90), PauseConfig(max_gap_ms=300)).status == "MEASURED"
    flagged = tuple(
        replace(s, frame_id=s.frame_id * 11, continuous_from_previous=i != 2)
        for i, s in enumerate(samples((0, 50, 100, 150)))
    )
    with pytest.raises(ValueError, match="discontinuous"):
        align_tracks(track(flagged), track(flagged))
    result = align_tracks(track(flagged), track(flagged), DtwConfig(missing_policy="exclude"))
    assert result.reference_gap_before_ids == (22,)
    assert result.coverage_status == "PARTIAL"


def test_original_gaps_survive_downsampling_without_inventing_dense_source_gaps():
    dense = tuple(AngleSample(i * 7, i * 100, (45, 45)) for i in range(31))
    config = DtwConfig(max_selected_samples=3)
    result = align_tracks(track(dense), track(dense), config)
    assert result.frame_pairs == ((0, 0), (105, 105), (210, 210))
    assert result.reference_gap_before_ids == () and result.coverage_status == "FULLY_OBSERVED"
    # A producer flag at an observation not selected into the path still survives.
    flagged = tuple(replace(s, continuous_from_previous=i != 7) for i, s in enumerate(dense))
    result = align_tracks(track(flagged), track(flagged), replace(config, missing_policy="exclude"))
    assert 49 not in {a for a, _ in result.frame_pairs}
    assert result.reference_gap_before_ids == (49,) and result.coverage_status == "PARTIAL"


def test_missing_endpoint_candidate_is_explicitly_partial_and_not_display_ready():
    binding, reference, attempt = inputs()
    mask = tuple(i not in (0, len(attempt.track.samples) - 1) for i in range(len(attempt.track.samples)))
    result = evaluate_angle_candidate(
        binding,
        reference,
        replace(attempt, received_mask=mask),
        alignment_config=DtwConfig(missing_policy="exclude"),
    )
    assert result.status == result.alignment_status == "PARTIAL"
    assert "INCOMPLETE_ALIGNMENT_ENDPOINT_COVERAGE" in result.alignment_reason_codes
    assert result.alignment.endpoint_coverage == "INCOMPLETE"
    assert result.pause.duration_ms is None


def test_candidate_gap_policy_mismatch_is_unavailable_not_inconsistent_measurement():
    binding, reference, attempt = inputs()
    result = evaluate_angle_candidate(
        binding, reference, attempt, alignment_config=DtwConfig(max_observation_gap_ms=300)
    )
    assert result.status == "UNAVAILABLE"
    assert result.reason_codes == ("INCOMPATIBLE_OBSERVATION_GAP_POLICY",)


def test_appendix_b_remains_fully_observed_with_repeated_dtw_mappings():
    reference = load_synthetic_angles("angle_reference_61.json", bilateral=True).samples
    attempt = load_synthetic_angles("angle_paused_106.json", bilateral=True).samples
    result = align_angles(reference, attempt)
    assert len(reference) == 61 and len(attempt) == 106
    assert result.raw_cost_deg == 0 and result.coverage_status == "FULLY_OBSERVED"
    assert sum(ref == 15 for ref, _ in result.frame_pairs) == 46
    assert measure_angle_holds(attempt, (81, 81)).duration_ms == 1500


@pytest.mark.parametrize("value", [0, -1, True, float("nan"), float("inf")])
def test_invalid_temporal_config_rejected(value):
    with pytest.raises(ValueError):
        DtwConfig(max_observation_gap_ms=value)
