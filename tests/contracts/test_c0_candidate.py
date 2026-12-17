"""Isolated C0 proposals tested against actual P3/P4 synthetic outputs."""

import json
from copy import deepcopy
from pathlib import Path

import pytest
from app.contracts.models import ExerciseId
from app.perception import FeatureConfig
from app.replay.perception_adapter import ReferenceBinding, adapt_prepared, prepare_bound_pair
from app.review.domain import create_review_plan, parse_review_command
from fastapi.testclient import TestClient
from pydantic import ValidationError
from tests.replay.test_perception_integration import sequences

from contracts.candidate.v1.models import (
    AnalysisSubmission,
    AnalysisView,
    DeletionResponse,
    ErrorEnvelope,
    HistoryResponse,
    ReferenceResponse,
    ReplayResponse,
    ReviewRequest,
    ReviewResponse,
    SessionCreate,
    SessionCreatedResponse,
    SessionResponse,
)

ROOT = Path(__file__).resolve().parents[2]


def candidate_view(exercise):
    reference, attempt = sequences()
    config = FeatureConfig(up_vector=(0, -1, 0))
    binding_fact = ReferenceBinding("synthetic-ref", 1, True, exercise)
    bound = prepare_bound_pair(reference, attempt, exercise, config, binding_fact)
    result = adapt_prepared(bound, reference, attempt, exercise, config, binding_fact)
    binding = dict(
        session_id="synthetic-session",
        analysis_id="synthetic-analysis",
        reference_id="synthetic-ref",
        reference_revision=1,
        exercise_id=exercise.value,
    )

    def sequence(source):
        return dict(
            schema_version="1.0-candidate",
            source="SYNTHETIC",
            coordinate_space="WORLD_M",
            pipeline_version="synthetic-v1",
            framing_revision="synthetic-v1",
            coordinate_version="synthetic-v1",
            frames=[f.model_dump(mode="json") for f in source.frames],
        )

    def quality(source, q):
        return dict(
            status=q.status.value,
            received_frame_ids=[f.frame_index for f in source.frames],
            valid_mask=q.valid_mask,
            reason_codes=q.reason_codes,
            config_version=q.config_version,
            gap_before_ids=[],
        )

    def rows(values):
        return [
            dict(
                frame_index=r["frame_index"],
                t_ms=r["t_ms"],
                left_deg=r["angles_deg"]["LEFT"] if r["valid"] else None,
                right_deg=r["angles_deg"]["RIGHT"] if r["valid"] else None,
                extractor_version=r["extractor_version"],
            )
            for r in values
        ]

    pause = result.replay.pause
    alignment = result.replay.alignment
    features = result.prepared.features
    view = dict(
        binding=binding,
        reference=sequence(reference),
        attempt=sequence(attempt),
        reference_quality=quality(reference, result.prepared.reference_quality),
        attempt_quality=quality(attempt, result.prepared.attempt_quality),
        features=[
            dict(side=s, reference_excursion_deg=f.reference_deg, attempt_excursion_deg=f.observed_deg)
            for s, f in features.per_side.items()
        ],
        trunk_lean_abs_deg=features.trunk_lean_deg,
        trunk_lean_rel_deg=features.trunk_lean_difference_deg,
        feature_version=features.extractor_version,
        calibration_version="synthetic-v1",
        pause=dict(
            status=pause.status,
            longest_ms=pause.duration_ms,
            intervals=[
                dict(
                    start_frame_id=i.start_frame_id,
                    end_frame_id=i.end_frame_id,
                    start_ms=i.start_ms,
                    end_ms=i.end_ms,
                )
                for i in pause.intervals
            ],
            reason_codes=list(pause.reason_codes),
            algorithm_version=pause.algorithm_version,
            config_version=pause.config.config_version,
        ),
        alignment=dict(
            status="AVAILABLE" if alignment.coverage_status == "FULLY_OBSERVED" else "PARTIAL",
            pairs=alignment.frame_pairs,
            raw_cost_deg=alignment.raw_cost_deg,
            mean_cost_deg=alignment.mean_path_cost_deg,
            reference_gap_before_ids=alignment.reference_gap_before_ids,
            attempt_gap_before_ids=alignment.attempt_gap_before_ids,
            algorithm_version=alignment.algorithm_version,
            config_version=alignment.config.config_version,
            reason_codes=[],
        ),
        priority=result.fuzzy.priority,
        fired_rules=[
            dict(rule_id=r.rule_id, strength=r.strength, version=result.fuzzy.rule_version)
            for r in result.fuzzy.fired_rules
        ],
        statements=[],
        reason_codes=[],
        prepared=dict(
            binding=binding,
            reference_angles=rows(result.prepared.reference_angles),
            attempt_angles=rows(result.prepared.attempt_angles),
            feature_version=features.extractor_version,
            calibration_version="synthetic-v1",
            source_digest=result.source_digest,
            prepared_digest=bound.prepared_digest,
            reason_codes=list(result.prepared.reasons),
        ),
        profile=dict(
            version="synthetic-v1",
            exercise_id=exercise.value,
            coordinate_version="synthetic-v1",
            pipeline_version="synthetic-v1",
            framing_revision="synthetic-v1",
            left=dict(shoulder=11, elbow=13, hip=23),
            right=dict(shoulder=12, elbow=14, hip=24),
            up_vector=(0, -1, 0),
            display_edges=[],
            projection_version=None,
            display_mirrored=False,
        ),
    )
    return view


@pytest.mark.parametrize("exercise", list(ExerciseId))
def test_real_producer_pause_fuzzy_and_original_ids_fit_candidate(exercise):
    view = AnalysisView.model_validate(candidate_view(exercise))
    assert view.pause.longest_ms == pytest.approx(1500)
    assert view.priority == "MEDIUM" and view.fired_rules
    assert view.alignment.raw_cost_deg == pytest.approx(0, abs=1e-10)
    assert len(view.attempt.frames) == len(view.attempt_quality.valid_mask) == 106


@pytest.mark.parametrize("change", ["mask", "time", "path", "binding", "unavailable", "version"])
def test_reject_incompatible_payload(change):
    data = deepcopy(candidate_view(ExerciseId.FORWARD_ARM_RAISE))
    if change == "mask":
        data["attempt_quality"]["valid_mask"].pop()
    elif change == "time":
        data["attempt"]["frames"][1]["t_ms"] = 0
    elif change == "path":
        data["alignment"]["pairs"] = [(99999, 0)]
    elif change == "binding":
        data["prepared"]["binding"] = dict(data["binding"], reference_revision=2)
    elif change == "unavailable":
        data["pause"]["status"] = "UNAVAILABLE"
    elif change == "version":
        data["reference"]["schema_version"] = "unknown"
    with pytest.raises(ValidationError):
        AnalysisView.model_validate(data)


def test_review_and_error_examples():
    examples = ROOT / "contracts/candidate/v1/examples"
    request = json.loads((examples / "review-request.json").read_text(encoding="utf-8"))
    assert ReviewRequest.model_validate(request).action == "CORRECT"
    with pytest.raises(ValidationError):
        ReviewRequest.model_validate(dict(request, reviewer_id="forged"))
    with pytest.raises(ValidationError):
        ReviewRequest.model_validate(dict(request, reason=""))
    error = json.loads((examples / "conflict.json").read_text(encoding="utf-8"))
    assert ErrorEnvelope.model_validate(error).error.code == "CONFLICT"


def test_candidate_review_maps_to_existing_planner():
    from tests.test_review_domain import CONTEXT

    payload = dict(
        action="CORRECT",
        statement_id="statement1",
        text="Synthetic correction",
        reason="Synthetic reason",
        analysis_id=CONTEXT.analysis_id,
        reference_revision=CONTEXT.reference_revision,
        expected_revision=0,
        idempotency_key="synthetic-key",
        supersedes_id=None,
    )
    request = ReviewRequest.model_validate(payload)
    plan = create_review_plan(CONTEXT, parse_review_command(request.model_dump()), ())
    assert plan.command.statement_id == request.statement_id
    assert plan.actor_id == CONTEXT.actor_id


def test_existing_not_found_error_envelope_is_compatible():
    from app.main import create_app

    response = TestClient(create_app()).get("/api/v1/c0-nonexistent")
    assert response.status_code == 404
    assert ErrorEnvelope.model_validate(response.json()).error.code == "NOT_FOUND"


@pytest.mark.parametrize(
    ("name", "model"),
    [
        ("replay-unavailable", ReplayResponse),
        ("session", SessionResponse),
        ("reference", ReferenceResponse),
        ("review-receipt", ReviewResponse),
        ("review-history", HistoryResponse),
        ("analysis-submission", AnalysisSubmission),
        ("deletion", DeletionResponse),
        ("session-create", SessionCreate),
        ("session-created", SessionCreatedResponse),
    ],
)
def test_published_examples_match_candidate(name, model):
    path = ROOT / "contracts/candidate/v1/examples" / (name + ".json")
    model.model_validate_json(path.read_text(encoding="utf-8"))
