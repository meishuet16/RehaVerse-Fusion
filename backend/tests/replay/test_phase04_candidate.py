"""Synthetic producer facts, not P3 geometry, real gates, approval or C0 evidence."""

import hashlib
import json
import os
from dataclasses import asdict, replace
from pathlib import Path

import pytest

from app.replay import candidate_adapter
from app.replay.angle_dtw import DtwConfig
from app.replay.angle_track import AngleTrack
from app.replay.candidate_adapter import CandidateAngleInput, CandidateReference, evaluate_angle_candidate
from app.replay.pause_experiment import result_json
from app.replay.track_pause import ReferenceExcursions

from .annotations import ASCENDING_HOLD_DURATION_MS
from .helpers import ROOT, load_synthetic_angles


def inputs(exercise="FORWARD_ARM_RAISE"):
    """Explicit test doubles only. Equal channels do not establish bilateral geometry."""
    sources = []
    for name, origin, step in (("angle_reference_61.json", 100, 3), ("angle_paused_106.json", 1000, 7)):
        fixture = load_synthetic_angles(name, bilateral=True)
        track = AngleTrack(
            tuple(replace(sample, frame_id=origin + step * i) for i, sample in enumerate(fixture.samples)),
            fixture.active_sides,
            exercise,
            "synthetic-angle-feature-v1",
            "SYNTHETIC_NO_LANDMARK_GEOMETRY",
        )
        sources.append(
            CandidateAngleInput(
                track,
                track.position_to_frame_id,
                (True,) * len(track.samples),
                "RECEIVED_POSITION",
                "synthetic-position-mask-v1",
                "ASSESSABLE",
                "synthetic-gate-fact-v1",
                "synthetic-producer-v1",
                "synthetic-reference",
                2,
            )
        )
    reference, attempt = sources
    excursions = ReferenceExcursions(
        reference.track.active_sides,
        (81.0, 81.0),
        exercise,
        reference.track.feature_version,
        reference.track.coordinate_profile,
    )
    return CandidateReference("synthetic-reference", 2, True, excursions), reference, attempt


@pytest.mark.parametrize("exercise", ["FORWARD_ARM_RAISE", "SHOULDER_ABDUCTION"])
def test_complete_bilateral_angle_handoff_keeps_sparse_ids_times_and_versions(exercise):
    binding, reference, attempt = inputs(exercise)
    before = asdict(reference), asdict(attempt), asdict(binding)
    result = evaluate_angle_candidate(binding, reference, attempt)
    assert result.status == result.alignment_status == "AVAILABLE"
    assert result.contract_status == "INTERNAL_NOT_C0_APPROVED"
    assert result.pause.duration_ms == ASCENDING_HOLD_DURATION_MS
    assert result.pause.longest_interval.start_frame_id == 1105
    assert result.pause.longest_interval.end_frame_id == 1420
    assert result.alignment.raw_cost_deg == result.alignment.mean_path_cost_deg == 0
    assert result.alignment.frame_pairs[0] == (100, 1000)
    assert result.alignment.frame_pairs[-1] == (280, 1735)
    assert result.alignment.frame_pairs[60] == (145, 1420)
    assert len(result.alignment.frame_pairs) == 106
    assert sum(ref_id == 145 for ref_id, _ in result.alignment.frame_pairs) == 46
    assert before == (asdict(reference), asdict(attempt), asdict(binding))


@pytest.mark.parametrize(
    "case,reason",
    [
        ("missing_binding", "MISSING_REFERENCE"),
        ("missing_reference", "MISSING_REFERENCE"),
        ("missing_attempt", "MISSING_ATTEMPT"),
        ("unapproved", "REFERENCE_NOT_APPROVED"),
        ("binding_bool_revision", "INVALID_REFERENCE_BINDING"),
        ("revision", "REFERENCE_REVISION_MISMATCH"),
        ("reference_id", "REFERENCE_REVISION_MISMATCH"),
        ("reference_gate", "REFERENCE_GATE_REJECTED"),
        ("attempt_gate", "ATTEMPT_GATE_REJECTED"),
        ("unknown_gate", "ATTEMPT_QUALITY_UNAVAILABLE"),
        ("missing_angles", "ATTEMPT_ANGLES_UNAVAILABLE"),
        ("missing_feature", "REFERENCE_FEATURE_UNAVAILABLE"),
        ("bad_excursion", "INVALID_REFERENCE_EXCURSION"),
        ("feature_metadata", "INCOMPATIBLE_REFERENCE_FEATURE"),
        ("exercise", "INCOMPATIBLE_METADATA"),
        ("feature_version", "INCOMPATIBLE_METADATA"),
        ("coordinates", "INCOMPATIBLE_METADATA"),
        ("pipeline", "INCOMPATIBLE_PRODUCER_VERSION"),
        ("mask_policy", "INCOMPATIBLE_PRODUCER_VERSION"),
        ("quality_version", "INCOMPATIBLE_PRODUCER_VERSION"),
        ("missing_version", "MISSING_PRODUCER_VERSION"),
        ("mask_basis", "UNSUPPORTED_MASK_BASIS"),
        ("mutable_mask", "MUTABLE_MASK"),
        ("mask_ids", "MASK_FRAME_ASSOCIATION_MISMATCH"),
        ("mask_length", "MASK_LENGTH_MISMATCH"),
        ("non_boolean_mask", "INVALID_MASK"),
        ("unilateral", "BILATERAL_INPUT_REQUIRED"),
    ],
)
def test_invalid_boundaries_withhold_both_components_before_algorithms(monkeypatch, case, reason):
    binding, reference, attempt = inputs()
    if case == "missing_binding":
        binding = None
    elif case == "missing_reference":
        reference = None
    elif case == "missing_attempt":
        attempt = None
    elif case == "unapproved":
        binding = replace(binding, approved=False)
    elif case == "binding_bool_revision":
        binding = replace(binding, revision=True)
    elif case == "revision":
        attempt = replace(attempt, reference_revision=1)
    elif case == "reference_id":
        attempt = replace(attempt, reference_id="other-reference")
    elif case == "reference_gate":
        reference = replace(reference, quality_status="UNASSESSABLE")
    elif case == "attempt_gate":
        attempt = replace(attempt, quality_status="UNASSESSABLE")
    elif case == "unknown_gate":
        attempt = replace(attempt, quality_status="UNKNOWN")
    elif case == "missing_angles":
        attempt = replace(attempt, track=None)
    elif case == "missing_feature":
        binding = replace(binding, excursions=None)
    elif case == "bad_excursion":
        binding = replace(binding, excursions=replace(binding.excursions, excursions_deg=(81, float("nan"))))
    elif case == "feature_metadata":
        binding = replace(binding, excursions=replace(binding.excursions, feature_version="other"))
    elif case == "exercise":
        attempt = replace(attempt, track=replace(attempt.track, exercise="SHOULDER_ABDUCTION"))
    elif case == "feature_version":
        attempt = replace(attempt, track=replace(attempt.track, feature_version="other"))
    elif case == "coordinates":
        attempt = replace(attempt, track=replace(attempt.track, coordinate_profile="other"))
    elif case == "pipeline":
        attempt = replace(attempt, pipeline_version="other")
    elif case == "mask_policy":
        attempt = replace(attempt, mask_policy_version="other")
    elif case == "quality_version":
        attempt = replace(attempt, quality_config_version="other")
    elif case == "missing_version":
        attempt = replace(attempt, pipeline_version="")
    elif case == "mask_basis":
        attempt = replace(attempt, mask_basis="SPARSE_FRAME_ID")
    elif case == "mutable_mask":
        attempt = replace(attempt, received_mask=list(attempt.received_mask))
    elif case == "mask_ids":
        attempt = replace(attempt, mask_frame_ids=attempt.mask_frame_ids[::-1])
    elif case == "mask_length":
        attempt = replace(attempt, received_mask=attempt.received_mask[:-1])
    elif case == "non_boolean_mask":
        attempt = replace(attempt, received_mask=(1,) + attempt.received_mask[1:])
    elif case == "unilateral":
        attempt = replace(
            attempt,
            track=replace(
                attempt.track,
                active_sides=("LEFT",),
                samples=tuple(
                    replace(sample, angles_deg=(sample.angles_deg[0],)) for sample in attempt.track.samples
                ),
            ),
        )
    monkeypatch.setattr(
        candidate_adapter, "measure_track_holds", lambda *a, **kw: pytest.fail("pause must not run")
    )
    monkeypatch.setattr(candidate_adapter, "align_tracks", lambda *a, **kw: pytest.fail("DTW must not run"))
    result = evaluate_angle_candidate(binding, reference, attempt)
    assert result.status == result.alignment_status == "UNAVAILABLE"
    assert result.reason_codes == (reason,)
    assert result.pause.duration_ms is None and result.alignment is None


def test_positional_missing_mask_is_not_indexed_by_sparse_id_or_zero_imputed():
    binding, reference, attempt = inputs()
    mask = tuple(i != 30 for i in range(106))
    missing = replace(attempt, received_mask=mask)
    strict = evaluate_angle_candidate(binding, reference, missing)
    assert strict.pause.status == "UNAVAILABLE" and strict.pause.duration_ms is None
    assert strict.alignment is None
    excluded = evaluate_angle_candidate(
        binding, reference, missing, alignment_config=DtwConfig(missing_policy="exclude")
    )
    assert excluded.status == "PARTIAL" and excluded.alignment_status == "AVAILABLE"
    assert excluded.pause.duration_ms is None
    assert excluded.alignment.excluded_attempt_ids == (1210,)
    assert all(attempt_id != 1210 for _, attempt_id in excluded.alignment.frame_pairs)
    assert 1217 in excluded.alignment.attempt_gap_before_ids
    assert attempt.track.samples[30].angles_deg is not None


@pytest.mark.parametrize("observed", [0, 1])
def test_structurally_insufficient_observations_stop_before_numerical_work(monkeypatch, observed):
    binding, reference, attempt = inputs()
    attempt = replace(attempt, received_mask=tuple(i < observed for i in range(106)))
    monkeypatch.setattr(candidate_adapter, "measure_track_holds", lambda *a, **kw: pytest.fail("pause ran"))
    monkeypatch.setattr(candidate_adapter, "align_tracks", lambda *a, **kw: pytest.fail("DTW ran"))
    result = evaluate_angle_candidate(binding, reference, attempt)
    assert result.status == "UNAVAILABLE"
    assert result.reason_codes == (
        ("ATTEMPT_NO_OBSERVATIONS" if observed == 0 else "ATTEMPT_INSUFFICIENT_OBSERVATIONS"),
    )


def test_explicit_discontinuity_and_source_cap_do_not_create_success():
    binding, reference, attempt = inputs()
    track = replace(
        attempt.track,
        samples=tuple(
            replace(sample, continuous_from_previous=False) if i == 30 else sample
            for i, sample in enumerate(attempt.track.samples)
        ),
    )
    result = evaluate_angle_candidate(binding, reference, replace(attempt, track=track))
    assert result.pause.duration_ms is None and result.alignment is None
    capped = evaluate_angle_candidate(
        binding, reference, attempt, alignment_config=DtwConfig(max_source_samples=60)
    )
    assert capped.reason_codes == ("SOURCE_LIMIT_EXCEEDED",)


def test_gate_fact_is_not_overridden_by_ratio_or_other_available_features():
    binding, reference, attempt = inputs()
    for mask in [tuple(i < 45 for i in range(61)), (True, True, True, True, False)]:
        track = replace(attempt.track, samples=attempt.track.samples[: len(mask)])
        rejected = replace(
            attempt,
            track=track,
            mask_frame_ids=track.position_to_frame_id,
            received_mask=mask,
            quality_status="UNASSESSABLE",
        )
        assert evaluate_angle_candidate(binding, reference, rejected).reason_codes == (
            "ATTEMPT_GATE_REJECTED",
        )
    # 45/61 is below 80%; 4/5 meets the ratio alone, not all gate criteria.
    # These external rejection facts are test doubles, not a second P4 gate.


def test_executed_typed_example_and_optional_explicit_artifact_output():
    binding, reference, attempt = inputs()
    result = evaluate_angle_candidate(binding, reference, attempt)
    rejected = evaluate_angle_candidate(binding, reference, replace(attempt, quality_status="UNASSESSABLE"))
    payload = {
        "provenance": "SYNTHETIC_TEST_BOUNDARY_FACTS_NOT_C0_OR_GEOMETRY_APPROVAL",
        "bilateral_note": load_synthetic_angles("angle_reference_61.json", bilateral=True).provenance,
        "command": "P4_PHASE04_EXAMPLE=<output> python -m pytest tests/replay/test_phase04_candidate.py -q",
        "reference_binding": asdict(binding),
        "reference_input": asdict(reference),
        "attempt_input": asdict(attempt),
        "executed_output": asdict(result) | {"pause": result_json(result.pause)},
        "executed_rejection": asdict(rejected) | {"pause": result_json(rejected.pause)},
        "fixture_sha256_lf": {
            name: hashlib.sha256(
                (ROOT / "fixtures/synthetic" / name).read_bytes().replace(b"\r\n", b"\n")
            ).hexdigest()
            for name in ("angle_reference_61.json", "angle_paused_106.json")
        },
        "source_sha256_lf": {
            name: hashlib.sha256(
                (ROOT / "backend/app/replay" / name).read_bytes().replace(b"\r\n", b"\n")
            ).hexdigest()
            for name in (
                "candidate_adapter.py",
                "angle_track.py",
                "angle_inputs.py",
                "angle_pause.py",
                "angle_dtw.py",
                "track_pause.py",
                "track_alignment.py",
            )
        },
    }
    encoded = json.dumps(payload, indent=2, allow_nan=False)
    decoded = json.loads(encoded)
    assert decoded["executed_output"]["alignment"]["frame_pairs"][60] == [145, 1420]
    assert decoded["executed_rejection"]["pause"]["duration_ms"] is None
    output = os.environ.get("P4_PHASE04_EXAMPLE")
    if output:
        Path(output).write_text(encoded + "\n", encoding="utf-8")
