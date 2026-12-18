"""Session creation: server identity, retries and reference revision rules."""

from __future__ import annotations

from typing import Any

import pytest

from app.core.config import Settings
from tests.p1_support import API, EXERCISE, World


@pytest.fixture
def world(settings: Settings) -> World:
    return World(settings)


def create(world: World, reference: tuple[str, int], *, name: str = "trainee", **overrides: Any):
    body = {
        "reference_id": reference[0],
        "reference_revision": reference[1],
        "exercise_id": EXERCISE,
        "idempotency_key": "create-1",
        **overrides,
    }
    return world.client(name).post(f"{API}/sessions", json=body)


def count(world: World) -> int:
    with world.db.connection() as conn:
        return conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]


def test_sessions_require_identity(world: World) -> None:
    client = world.client()
    assert client.get(f"{API}/sessions").status_code == 401
    assert client.get(f"{API}/sessions/anything").status_code == 401
    assert client.post(f"{API}/sessions", json={}).status_code == 401


def test_create_issues_a_server_side_identity(world: World) -> None:
    response = create(world, world.reference())
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["status"] == "CREATED"
    with world.db.connection() as conn:
        row = conn.execute("SELECT trainee_id FROM sessions").fetchone()
    assert row["trainee_id"] == world.ids["trainee"]


@pytest.mark.parametrize("field", ["actor_id", "trainee_id", "role", "session_id"])
def test_forged_identity_fields_are_rejected(world: World, field: str) -> None:
    response = create(world, world.reference(), **{field: world.ids["other_trainee"]})
    assert response.status_code == 422
    assert count(world) == 0


@pytest.mark.parametrize("name", ["supervisor", "evaluator"])
def test_only_trainees_create_sessions(world: World, name: str) -> None:
    assert create(world, world.reference(), name=name).status_code == 403


def test_same_key_and_body_returns_the_committed_session(world: World) -> None:
    reference = world.reference()
    first = create(world, reference).json()["data"]
    again = create(world, reference).json()["data"]
    assert again == first and count(world) == 1


def test_same_key_with_a_different_body_conflicts(world: World) -> None:
    reference = world.reference()
    create(world, reference)
    assert create(world, world.reference()).status_code == 409
    assert count(world) == 1


def test_retry_keys_are_scoped_to_the_actor(world: World) -> None:
    reference = world.reference()
    first = create(world, reference).json()["data"]
    other = create(world, reference, name="other_trainee").json()["data"]
    assert first["session_id"] != other["session_id"]


def test_stale_revision_is_rejected(world: World) -> None:
    reference_id, _ = world.reference()
    world.reference(reference_id=reference_id)
    assert create(world, (reference_id, 1)).status_code == 409
    assert count(world) == 0


def test_withdrawn_revision_is_rejected(world: World) -> None:
    reference = world.reference()
    path = f"{API}/references/{reference[0]}/revisions/1/withdraw"
    assert world.client("supervisor").post(path).status_code == 200
    assert create(world, reference).status_code == 409


def test_draft_and_unknown_references_are_concealed(world: World) -> None:
    draft = world.draft().json()["data"]
    assert create(world, (draft["reference_id"], 1)).status_code == 404
    assert create(world, ("no-such-reference", 1)).status_code == 404


def test_exercise_mismatch_is_rejected(world: World) -> None:
    response = create(world, world.reference(), exercise_id="SHOULDER_ABDUCTION")
    assert response.status_code == 422


def test_unsupported_exercise_is_rejected(world: World) -> None:
    assert create(world, world.reference(), exercise_id="SQUAT").status_code == 422


def test_unanalysed_session_is_not_listed_and_has_no_view_yet(world: World) -> None:
    session_id = create(world, world.reference()).json()["data"]["session_id"]
    assert world.client("trainee").get(f"{API}/sessions").json()["data"] == []
    assert world.client("trainee").get(f"{API}/sessions/{session_id}").status_code == 409
    assert world.client("other_trainee").get(f"{API}/sessions/{session_id}").status_code == 404
    assert world.client("supervisor").get(f"{API}/sessions/{session_id}").status_code == 404
