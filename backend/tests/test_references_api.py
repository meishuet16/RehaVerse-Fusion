"""Reference revisions: roles, quality policy, immutability and compatible listing."""

from __future__ import annotations

import sqlite3

import pytest

from app.core.config import Settings
from tests.p1_support import API, EXERCISE, REFERENCE_ANGLES, World, sequence_json


@pytest.fixture
def world(settings: Settings) -> World:
    return World(settings)


def listed(world: World, name: str = "trainee", exercise: str = EXERCISE):
    response = world.client(name).get(f"{API}/references", params={"exercise_id": exercise})
    assert response.status_code == 200, response.text
    return response.json()["data"]


def test_references_require_identity(world: World) -> None:
    client = world.client()
    assert client.get(f"{API}/references", params={"exercise_id": EXERCISE}).status_code == 401
    assert client.get(f"{API}/references/x/revisions/1").status_code == 401


def test_evaluator_cannot_read_references(world: World) -> None:
    response = world.client("evaluator").get(f"{API}/references", params={"exercise_id": EXERCISE})
    assert response.status_code == 403


def test_empty_state(world: World) -> None:
    assert listed(world) == []


def test_draft_is_hidden_until_approved(world: World) -> None:
    data = world.draft().json()["data"]
    path = f"{API}/references/{data['reference_id']}/revisions/1"
    assert listed(world) == []
    assert world.client("trainee").get(path).status_code == 404
    assert world.client("other_supervisor").get(path).status_code == 404
    assert [r["approval_status"] for r in listed(world, "supervisor")] == ["DRAFT"]
    assert world.client("supervisor").post(path + "/approve").status_code == 200
    assert [r["approval_status"] for r in listed(world)] == ["APPROVED"]
    view = world.client("trainee").get(path).json()["data"]
    assert len(view["sequence"]["frames"]) == 61


@pytest.mark.parametrize("name", ["trainee", "evaluator"])
def test_only_supervisors_create(world: World, name: str) -> None:
    response = world.client(name).post(
        f"{API}/references",
        json={
            "exercise_id": EXERCISE,
            "name": "x",
            "provenance": "x",
            "sequence": sequence_json(REFERENCE_ANGLES),
        },
    )
    assert response.status_code == 403


def test_trainee_cannot_approve(world: World) -> None:
    data = world.draft().json()["data"]
    path = f"{API}/references/{data['reference_id']}/revisions/1/approve"
    assert world.client("trainee").post(path).status_code == 403


def test_other_supervisor_cannot_approve_a_draft(world: World) -> None:
    data = world.draft().json()["data"]
    path = f"{API}/references/{data['reference_id']}/revisions/1/approve"
    assert world.client("other_supervisor").post(path).status_code == 404


def test_approve_is_idempotent(world: World) -> None:
    reference_id, _ = world.reference()
    path = f"{API}/references/{reference_id}/revisions/1/approve"
    assert world.client("supervisor").post(path).status_code == 200


def test_unsupported_exercise(world: World) -> None:
    assert world.draft(exercise="SQUAT").status_code == 422


def test_low_quality_recording_is_rejected_with_reasons(world: World) -> None:
    response = world.draft(sequence=sequence_json(REFERENCE_ANGLES, invalid=set(range(45, 61))))
    assert response.status_code == 422
    assert "LOW_USABLE_RATIO" in response.json()["error"]["details"]["reason_codes"]


def test_camera_recording_needs_a_verified_cadence(world: World) -> None:
    camera = {**sequence_json(REFERENCE_ANGLES), "source": "CAMERA"}
    response = world.draft(sequence=camera)
    assert response.status_code == 422
    assert "CADENCE_UNVERIFIED" in response.json()["error"]["details"]["reason_codes"]
    assert world.draft(sequence=camera, capture_fps=30).status_code == 201


def test_provenance_is_required(world: World) -> None:
    assert world.draft(provenance="").status_code == 422


def test_non_unit_vertical_is_rejected(world: World) -> None:
    assert world.draft(up_vector=[0, -2, 0]).status_code == 422


def test_revision_must_keep_its_exercise(world: World) -> None:
    reference_id, _ = world.reference()
    response = world.draft(reference_id=reference_id, exercise="SHOULDER_ABDUCTION")
    assert response.status_code == 422
    assert response.json()["error"]["details"]["reason_codes"] == ["EXERCISE_MISMATCH"]


def test_listing_is_per_exercise_and_latest_approved(world: World) -> None:
    reference_id, _ = world.reference()
    world.reference(reference_id=reference_id)
    assert [(r["reference_id"], r["revision"]) for r in listed(world)] == [(reference_id, 2)]
    assert listed(world, exercise="SHOULDER_ABDUCTION") == []


def test_withdrawn_revision_leaves_the_list(world: World) -> None:
    reference_id, _ = world.reference()
    path = f"{API}/references/{reference_id}/revisions/1"
    assert world.client("other_supervisor").post(path + "/withdraw").status_code == 403
    assert world.client("supervisor").post(path + "/withdraw").status_code == 200
    assert listed(world) == []
    assert world.client("supervisor").post(path + "/approve").status_code == 409


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE reference_revisions SET name = 'changed'",
        "UPDATE reference_revisions SET approval_status = 'DRAFT'",
        "UPDATE pose_sequences SET data = '{}'",
    ],
)
def test_approved_revision_is_immutable_in_the_database(world: World, statement: str) -> None:
    world.reference()
    with pytest.raises(sqlite3.IntegrityError, match="immutable"), world.db.transaction() as conn:
        conn.execute(statement)


def test_revision_number_is_unique(world: World) -> None:
    world.reference()
    with pytest.raises(sqlite3.IntegrityError), world.db.transaction() as conn:
        conn.execute(
            "INSERT INTO reference_revisions SELECT * FROM reference_revisions",
        )
