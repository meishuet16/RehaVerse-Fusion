"""The /analyse orchestrator: gate fixtures, complete and incomplete results, immutability."""

from __future__ import annotations

import sqlite3

import pytest

from app.core.config import Settings
from app.core.shared_contract import shared
from app.sessions import orchestrator
from tests.p1_support import API, REFERENCE_ANGLES, World, sequence_json


@pytest.fixture
def world(settings: Settings) -> World:
    return World(settings)


def summary(world: World, session_id: str):
    response = world.client("trainee").get(f"{API}/sessions/{session_id}/analysis")
    assert response.status_code == 200, response.text
    return response.json()["data"]


def test_complete_analysis_has_measured_and_rule_statements(world: World) -> None:
    session_id = world.session()
    response = world.analyse(session_id)
    assert response.status_code == 200, response.text
    assert response.json()["data"]["status"] == "ANALYSED"
    data = summary(world, session_id)
    assert data["priority"] in ("LOW", "MEDIUM", "HIGH")
    assert {s["source"] for s in data["statements"]} == {"MEASURED", "FUZZY_RULE"}
    assert all(s["source_refs"] for s in data["statements"])
    assert world.count("feedback_statements") == len(data["statements"])


def test_61_of_61_passes_the_gate(world: World) -> None:
    session_id = world.session()
    assert world.analyse(session_id, REFERENCE_ANGLES).json()["data"]["status"] == "ANALYSED"
    quality = summary(world, session_id)["attempt_quality"]
    assert (quality["usable_count"], quality["total_count"]) == (61, 61)
    assert quality["status"] == "ASSESSABLE"


def test_45_of_61_is_unassessable_with_counts_and_reasons(world: World) -> None:
    session_id = world.session()
    response = world.analyse(session_id, REFERENCE_ANGLES, invalid=set(range(45, 61)))
    assert response.json()["data"]["status"] == "UNASSESSABLE"
    data = summary(world, session_id)
    quality = data["attempt_quality"]
    assert (quality["usable_count"], quality["total_count"]) == (45, 61)
    assert "ATTEMPT_LOW_USABLE_RATIO" in data["reason_codes"]
    assert data["priority"] is None and data["statements"] == []


def test_nothing_is_inferred_after_a_failed_gate(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*_args, **_kwargs):
        raise AssertionError("downstream inference ran after a failed gate")

    monkeypatch.setattr(orchestrator, "prepare_bound_pair", forbidden)
    monkeypatch.setattr(orchestrator, "adapt_prepared", forbidden)
    session_id = world.session()
    response = world.analyse(session_id, REFERENCE_ANGLES, invalid=set(range(45, 61)))
    assert response.json()["data"]["status"] == "UNASSESSABLE"


def test_exactly_80_percent_passes_the_ratio(world: World) -> None:
    session_id = world.session()
    angles = (REFERENCE_ANGLES * 2)[:100]
    response = world.analyse(session_id, angles, invalid=set(range(4, 100, 5)))
    # The gate passes. P4 withholds the pause when any frame is missing, so this is not complete.
    assert response.json()["data"]["status"] == "ANALYSIS_INCOMPLETE"
    data = summary(world, session_id)
    quality = data["attempt_quality"]
    assert (quality["usable_count"], quality["total_count"], quality["usable_ratio"]) == (80, 100, 0.8)
    assert quality["status"] == "ASSESSABLE"
    assert "LOW_USABLE_RATIO" not in quality["reason_codes"]
    assert data["priority"] is None


def test_79_percent_fails_the_ratio(world: World) -> None:
    session_id = world.session()
    angles = (REFERENCE_ANGLES * 2)[:100]
    response = world.analyse(session_id, angles, invalid=set(range(4, 100, 5)) | {51})
    assert response.json()["data"]["status"] == "UNASSESSABLE"
    assert "ATTEMPT_LOW_USABLE_RATIO" in summary(world, session_id)["reason_codes"]


@pytest.mark.parametrize(
    ("angles", "invalid", "reason"),
    [
        (REFERENCE_ANGLES[:29], None, "ATTEMPT_INSUFFICIENT_DATA"),
        ((REFERENCE_ANGLES * 2)[:100], set(range(40, 48)), "ATTEMPT_LONG_UNOBSERVED_GAP"),
    ],
)
def test_other_gate_limits(world: World, angles: list[float], invalid: set[int] | None, reason: str) -> None:
    session_id = world.session()
    assert world.analyse(session_id, angles, invalid=invalid).json()["data"]["status"] == "UNASSESSABLE"
    assert reason in summary(world, session_id)["reason_codes"]


def test_low_visibility_counts_as_a_failed_slot(world: World) -> None:
    sequence = sequence_json(REFERENCE_ANGLES)
    for frame in sequence["frames"][45:]:
        frame["landmarks"][0]["visibility"] = 0.49
    session_id = world.session()
    assert world.analyse(session_id, sequence=sequence).json()["data"]["status"] == "UNASSESSABLE"
    assert summary(world, session_id)["attempt_quality"]["usable_count"] == 45


def test_source_mismatch_is_unassessable(world: World) -> None:
    session_id = world.session()
    sequence = {**sequence_json(REFERENCE_ANGLES), "source": "CAMERA"}
    assert world.analyse(session_id, sequence=sequence).json()["data"]["status"] == "UNASSESSABLE"
    assert "INCOMPATIBLE_SOURCE" in summary(world, session_id)["reason_codes"]


def test_missing_calibration_withholds_priority(world: World) -> None:
    session_id = world.session(world.reference(up_vector=None))
    assert world.analyse(session_id).json()["data"]["status"] == "ANALYSIS_INCOMPLETE"
    data = summary(world, session_id)
    assert data["priority"] is None
    assert "VERTICAL_CALIBRATION_UNAVAILABLE" in data["reason_codes"]


def test_component_failure_is_an_explicit_incomplete_state(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_args, **_kwargs):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(orchestrator, "adapt_prepared", broken)
    session_id = world.session()
    response = world.analyse(session_id)
    assert response.json()["data"]["status"] == "ANALYSIS_INCOMPLETE"
    data = summary(world, session_id)
    assert data["reason_codes"] == ["ANALYSIS_COMPONENT_FAILED"]
    assert "secret" not in str(data)


def test_different_capture_profile_is_rejected_before_storage(world: World) -> None:
    session_id = world.session()
    sequence = {**sequence_json(REFERENCE_ANGLES), "framing_revision": "another-camera-view"}
    response = world.analyse(session_id, sequence=sequence)
    assert response.status_code == 422
    assert response.json()["error"]["details"]["reason_codes"] == ["INCOMPATIBLE_FRAMING_PROFILE"]
    assert world.count("analyses") == 0


@pytest.mark.parametrize(
    "override", [{"reference_id": "other"}, {"reference_revision": 2}, {"exercise_id": "SHOULDER_ABDUCTION"}]
)
def test_selector_must_match_the_created_session(world: World, override: dict) -> None:
    session_id = world.session()
    assert world.analyse(session_id, **override).status_code == 409


def test_reference_withdrawn_after_creation_blocks_analysis(world: World) -> None:
    reference = world.reference()
    session_id = world.session(reference)
    path = f"{API}/references/{reference[0]}/revisions/1/withdraw"
    assert world.client("supervisor").post(path).status_code == 200
    assert world.analyse(session_id).status_code == 409


def test_duplicate_submit_returns_the_committed_result(world: World) -> None:
    session_id = world.session()
    first = world.analyse(session_id).json()["data"]
    again = world.analyse(session_id).json()["data"]
    assert again == first and world.count("analyses") == 1


def test_same_key_with_a_different_attempt_conflicts(world: World) -> None:
    session_id = world.session()
    world.analyse(session_id)
    assert world.analyse(session_id, REFERENCE_ANGLES).status_code == 409


def test_a_session_is_analysed_once(world: World) -> None:
    session_id = world.session()
    world.analyse(session_id)
    assert world.analyse(session_id, key="analyse-2").status_code == 409


@pytest.mark.parametrize("name", ["other_trainee", "supervisor", "other_supervisor", "evaluator"])
def test_only_the_owner_can_analyse(world: World, name: str) -> None:
    session_id = world.session()
    assert world.analyse(session_id, name=name).status_code == 404
    assert world.count("analyses") == 0


def test_forged_actor_id_in_a_submission_is_rejected(world: World) -> None:
    session_id = world.session()
    assert world.analyse(session_id, trainee_id=world.ids["other_trainee"]).status_code == 422


def test_storage_failure_rolls_back_every_row(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.sessions import analysis

    def broken(*_args, **_kwargs):
        raise sqlite3.OperationalError("disk full")

    session_id = world.session()
    monkeypatch.setattr(analysis, "record_audit", broken)
    with pytest.raises(sqlite3.OperationalError):
        analysis.analyse(
            world.db,
            _actor(world),
            session_id,
            shared.AnalysisSubmission(
                reference_id=_column(world, "reference_id"),
                reference_revision=1,
                exercise_id="FORWARD_ARM_RAISE",
                attempt=sequence_json(REFERENCE_ANGLES),
                idempotency_key="analyse-1",
            ),
        )
    assert world.count("analyses") == 0 and world.count("feedback_statements") == 0
    assert _column(world, "status") == "CREATED"
    with world.db.connection() as conn:
        assert (
            conn.execute("SELECT COUNT(*) FROM pose_sequences WHERE session_id IS NOT NULL").fetchone()[0]
            == 0
        )


@pytest.mark.parametrize(
    "statement", ["UPDATE analyses SET status = 'ANALYSED'", "UPDATE feedback_statements SET text = 'x'"]
)
def test_stored_analysis_is_immutable(world: World, statement: str) -> None:
    world.analyse(world.session())
    with pytest.raises(sqlite3.IntegrityError, match="immutable"), world.db.transaction() as conn:
        conn.execute(statement)


def test_replay_is_not_registered_by_default(world: World) -> None:
    session_id = world.session()
    world.analyse(session_id)
    assert world.client("trainee").get(f"{API}/sessions/{session_id}/replay").status_code == 404


def test_replay_returns_the_stored_view_for_a_saved_session_only(settings: Settings) -> None:
    world = World(settings.model_copy(update={"feature_saved_replay": True}))
    from tests.p4_replay_access import enable_test_replay

    enable_test_replay(world.app)
    session_id = world.session()
    world.analyse(session_id)
    path = f"{API}/sessions/{session_id}/replay"
    assert world.client("trainee").get(path).status_code == 409
    with world.db.transaction() as conn:
        conn.execute("UPDATE sessions SET status = 'SAVED' WHERE session_id = ?", (session_id,))
    response = world.client("trainee").get(path)
    assert response.status_code == 200, response.text
    view = shared.AnalysisView.model_validate(response.json()["data"])
    assert view.pause.status == "MEASURED" and view.alignment.status == "AVAILABLE"
    assert len(view.attempt.frames) == 106 and len(view.reference.frames) == 61
    assert world.client("supervisor").get(path).status_code == 200
    for name in ("other_trainee", "other_supervisor", "evaluator"):
        assert world.client(name).get(path).status_code == 404


def _actor(world: World):
    from app.auth.service import Actor

    return Actor(world.ids["trainee"], "TRAINEE", "trainee")


def _column(world: World, column: str):
    with world.db.connection() as conn:
        return conn.execute("SELECT * FROM sessions").fetchone()[column]
