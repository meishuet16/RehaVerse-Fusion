"""Synthetic P1 fact doubles only; no real auth, stored replay or DB round trip."""

from dataclasses import replace

import pytest

from app.replay.saved_read_policy import SavedReplayFacts, check_saved_replay_read

FACTS = SavedReplayFacts(
    "test-owner",
    "TRAINEE",
    "test-owner",
    False,
    "test-session",
    "SAVED",
    "test-analysis",
    "test-session",
    "COMPLETE",
    "test-reference",
    2,
    "test-reference",
    2,
    True,
    "ASSESSABLE",
)


def test_own_trainee_and_assigned_supervisor_receive_only_exact_binding_decision():
    for facts in (FACTS, replace(FACTS, actor_id="test-supervisor", role="SUPERVISOR", assigned=True)):
        result = check_saved_replay_read(facts)
        assert result.status == "READY"
        assert result.binding == ("test-session", "test-analysis", "test-reference", 2)
    assert FACTS.reference_revision == 2


@pytest.mark.parametrize(
    "change,reason",
    [
        ({"actor_id": ""}, "UNAUTHENTICATED"),
        ({"actor_id": "other-trainee"}, "DENIED"),
        ({"role": "SUPERVISOR", "assigned": False}, "DENIED"),
        ({"role": "EVALUATOR"}, "DENIED"),
        ({"deleted": True}, "RESOURCE_UNAVAILABLE"),
        ({"analysis_id": ""}, "MISSING_RESOURCE"),
        ({"reference_available": False}, "REFERENCE_UNAVAILABLE"),
        ({"analysis_session_id": "other-session"}, "RESOURCE_BINDING_MISMATCH"),
        ({"analysis_reference_id": "other-reference"}, "RESOURCE_BINDING_MISMATCH"),
        ({"analysis_reference_revision": 1}, "RESOURCE_BINDING_MISMATCH"),
        ({"reference_revision": True}, "RESOURCE_BINDING_MISMATCH"),
        ({"quality_status": "UNASSESSABLE"}, "QUALITY_UNAVAILABLE"),
        ({"quality_status": "UNKNOWN"}, "QUALITY_UNAVAILABLE"),
        ({"session_status": "ANALYSED"}, "SAVED_REPLAY_UNAVAILABLE"),
        ({"session_status": "ANALYSIS_INCOMPLETE"}, "SAVED_REPLAY_UNAVAILABLE"),
        ({"analysis_status": "ANALYSIS_INCOMPLETE"}, "SAVED_REPLAY_UNAVAILABLE"),
    ],
)
def test_ineligible_binding_is_withheld_without_record_data(change, reason):
    result = check_saved_replay_read(replace(FACTS, **change))
    assert result.status == "UNAVAILABLE" and result.binding is None
    assert result.reason_codes == (reason,)


def test_denial_precedes_missing_resource_disclosure():
    result = check_saved_replay_read(
        replace(FACTS, actor_id="unassigned", role="SUPERVISOR", deleted=True, reference_available=False)
    )
    assert result.reason_codes == ("DENIED",)


def test_saved_replay_is_gated_and_requires_authentication(settings):
    from fastapi.testclient import TestClient

    from app.main import create_app

    path = "/api/v1/sessions/{session_id}/replay"
    for enabled in (False, True):
        app = create_app(settings.model_copy(update={"feature_saved_replay": enabled}))
        assert (path in app.openapi()["paths"]) is enabled
        with TestClient(app) as client:
            response = client.get("/api/v1/sessions/test-session/replay")
            assert response.status_code == (401 if enabled else 404)
            assert ("/api/v1/sessions/{session_id}/reviews" in app.openapi()["paths"]) is enabled
