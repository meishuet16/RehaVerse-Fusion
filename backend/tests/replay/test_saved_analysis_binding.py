"""Private read-policy checks using synthetic P1 facts and analysis attributes."""

from dataclasses import replace
from types import SimpleNamespace

import pytest

from app.replay.saved_read_policy import SavedAnalysisBindingError, SavedReplayFacts, validate_saved_analysis

FACTS = SavedReplayFacts(
    "owner",
    "TRAINEE",
    "owner",
    False,
    "session",
    "SAVED",
    "analysis",
    "session",
    "COMPLETE",
    "reference",
    2,
    "reference",
    2,
    True,
    "ASSESSABLE",
)


def analysis():
    binding = SimpleNamespace(
        session_id="session",
        analysis_id="analysis",
        reference_id="reference",
        reference_revision=2,
        exercise_id="FORWARD_ARM_RAISE",
    )
    return SimpleNamespace(
        binding=binding,
        prepared=SimpleNamespace(binding=binding),
        profile=SimpleNamespace(exercise_id=binding.exercise_id),
        reference=SimpleNamespace(source="APPROVED_RECORDING"),
        attempt=SimpleNamespace(source="APPROVED_RECORDING"),
        reference_quality=SimpleNamespace(status="ASSESSABLE"),
        attempt_quality=SimpleNamespace(status="ASSESSABLE"),
    )


def test_binding_requires_authorised_facts_and_preserves_the_analysis():
    result = analysis()
    assert validate_saved_analysis(result, FACTS, "FORWARD_ARM_RAISE") is result
    with pytest.raises(SavedAnalysisBindingError, match="DENIED"):
        validate_saved_analysis(result, replace(FACTS, actor_id="other"), "FORWARD_ARM_RAISE")


@pytest.mark.parametrize(
    "field,value",
    [
        ("session_id", "other"),
        ("analysis_id", "other"),
        ("reference_id", "other"),
        ("reference_revision", 1),
        ("exercise_id", "SHOULDER_ABDUCTION"),
    ],
)
def test_mismatched_analysis_binding_is_withheld(field, value):
    result = analysis()
    setattr(result.binding, field, value)
    with pytest.raises(SavedAnalysisBindingError, match="RESOURCE_BINDING_MISMATCH"):
        validate_saved_analysis(result, FACTS, "FORWARD_ARM_RAISE")


def test_unassessable_payload_cannot_pass_a_ready_fact():
    result = analysis()
    result.attempt_quality.status = "UNASSESSABLE"
    with pytest.raises(SavedAnalysisBindingError, match="QUALITY_UNAVAILABLE"):
        validate_saved_analysis(result, FACTS, "FORWARD_ARM_RAISE")


@pytest.mark.parametrize("reference", ["APPROVED_RECORDING", "CAMERA", "SYNTHETIC", None, "UNKNOWN"])
@pytest.mark.parametrize("attempt", ["APPROVED_RECORDING", "CAMERA", "SYNTHETIC", None, "UNKNOWN"])
def test_saved_read_requires_both_approved_sources(reference, attempt):
    result = analysis()
    result.reference.source = reference
    result.attempt.source = attempt
    if reference == attempt == "APPROVED_RECORDING":
        assert validate_saved_analysis(result, FACTS, "FORWARD_ARM_RAISE") is result
    else:
        with pytest.raises(SavedAnalysisBindingError, match="PROVENANCE_UNVERIFIED"):
            validate_saved_analysis(result, FACTS, "FORWARD_ARM_RAISE")
    assert result.reference.source == reference and result.attempt.source == attempt
