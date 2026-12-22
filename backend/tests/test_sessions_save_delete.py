"""Save, delete, access matrix, review handoff, size limits and restart persistence."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.auth import service as auth
from app.core.config import Settings
from app.core.errors import AppError
from app.main import create_app
from app.review.domain import ReviewProblem, create_review_plan, parse_review_command
from app.sessions import lifecycle
from app.sessions.access import review_context
from tests.p1_support import API, PASSWORD, REFERENCE_ANGLES, World


@pytest.fixture
def world(settings: Settings) -> World:
    return World(settings)


@pytest.fixture
def analysed(world: World) -> str:
    session_id = world.session()
    assert world.analyse(session_id).json()["data"]["status"] == "ANALYSED"
    return session_id


@pytest.fixture
def saved(world: World, analysed: str) -> str:
    assert save(world, analysed).status_code == 200
    return analysed


def save(world: World, session_id: str, name: str = "trainee"):
    return world.client(name).post(f"{API}/sessions/{session_id}/save")


def actor(world: World, name: str) -> auth.Actor:
    return auth.Actor(world.ids[name], World.ACCOUNTS[name], name)


# ---------------------------------------------------------------- save


def test_analyse_alone_does_not_save(world: World, analysed: str) -> None:
    data = world.client("trainee").get(f"{API}/sessions/{analysed}").json()["data"]
    assert data["status"] == "ANALYSED"
    assert world.client("supervisor").get(f"{API}/sessions").json()["data"] == []


def test_save_commits_history_state(world: World, analysed: str) -> None:
    response = save(world, analysed)
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "SAVED"
    listed = world.client("supervisor").get(f"{API}/sessions").json()["data"]
    assert [s["binding"]["session_id"] for s in listed] == [analysed]


def test_save_is_idempotent_and_does_not_recompute(world: World, analysed: str) -> None:
    first = save(world, analysed).json()["data"]
    with world.db.connection() as conn:
        before = conn.execute("SELECT saved_at FROM sessions").fetchone()[0]
    assert save(world, analysed).json()["data"] == first
    with world.db.connection() as conn:
        assert conn.execute("SELECT saved_at FROM sessions").fetchone()[0] == before
        count = conn.execute("SELECT COUNT(*) FROM audit_events WHERE action = 'SESSION_SAVED'").fetchone()
    assert count[0] == 1 and world.count("analyses") == 1


def test_unassessable_cannot_be_saved(world: World) -> None:
    session_id = world.session()
    world.analyse(session_id, REFERENCE_ANGLES, invalid=set(range(45, 61)))
    assert save(world, session_id).status_code == 409


def test_incomplete_cannot_be_saved(world: World) -> None:
    session_id = world.session(world.reference(up_vector=None))
    world.analyse(session_id)
    assert save(world, session_id).status_code == 409


def test_unanalysed_cannot_be_saved(world: World) -> None:
    assert save(world, world.session()).status_code == 409


@pytest.mark.parametrize("name", ["other_trainee", "supervisor", "other_supervisor", "evaluator"])
def test_only_the_owner_saves(world: World, analysed: str, name: str) -> None:
    assert save(world, analysed, name).status_code == 404


def test_save_rolls_back_when_the_transaction_fails(
    world: World, analysed: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_args, **_kwargs):
        raise sqlite3.OperationalError("disk full")

    monkeypatch.setattr(lifecycle, "record_audit", broken)
    with pytest.raises(sqlite3.OperationalError):
        lifecycle.save(world.db, actor(world, "trainee"), analysed)
    with world.db.connection() as conn:
        assert tuple(conn.execute("SELECT status, saved_at FROM sessions").fetchone()) == ("ANALYSED", None)


# ---------------------------------------------------------------- who can read


@pytest.mark.parametrize("suffix", ["", "/analysis"])
@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("trainee", 200),
        ("supervisor", 200),
        ("other_trainee", 404),
        ("other_supervisor", 404),
        ("evaluator", 404),
    ],
)
def test_saved_session_access(world: World, saved: str, suffix: str, name: str, expected: int) -> None:
    assert world.client(name).get(f"{API}/sessions/{saved}{suffix}").status_code == expected


@pytest.mark.parametrize("suffix", ["", "/analysis"])
def test_assigned_supervisor_cannot_read_before_save(world: World, analysed: str, suffix: str) -> None:
    assert world.client("supervisor").get(f"{API}/sessions/{analysed}{suffix}").status_code == 404


def test_concealed_and_missing_sessions_are_indistinguishable(world: World, saved: str) -> None:
    client = world.client("other_trainee")
    other = client.get(f"{API}/sessions/{saved}").json()["error"]
    missing = client.get(f"{API}/sessions/does-not-exist").json()["error"]
    assert other == missing


def test_lists_are_scoped(world: World, saved: str) -> None:
    assert len(world.client("trainee").get(f"{API}/sessions").json()["data"]) == 1
    assert world.client("other_trainee").get(f"{API}/sessions").json()["data"] == []
    assert world.client("other_supervisor").get(f"{API}/sessions").json()["data"] == []
    assert world.client("evaluator").get(f"{API}/sessions").status_code == 403


# ---------------------------------------------------------------- handoff to P4


def _command(context, statement_id=None):
    return parse_review_command(
        {
            "action": "NOTE",
            "statement_id": statement_id,
            "text": "Synthetic note",
            "reason": "",
            "expected_revision": 0,
            "idempotency_key": "review-1",
            "analysis_id": context.analysis_id,
            "reference_revision": context.reference_revision,
        }
    )


def test_assigned_supervisor_context_is_accepted_by_p4_planner(world: World, saved: str) -> None:
    with world.db.transaction() as conn:
        context = review_context(conn, actor(world, "supervisor"), saved)
    plan = create_review_plan(context, _command(context), ())
    assert plan.actor_id == world.ids["supervisor"]


def test_trainee_review_write_is_denied(world: World, saved: str) -> None:
    with world.db.transaction() as conn:
        context = review_context(conn, actor(world, "trainee"), saved)
    with pytest.raises(ReviewProblem, match="DENIED"):
        create_review_plan(context, _command(context), ())


@pytest.mark.parametrize("name", ["other_trainee", "other_supervisor", "evaluator"])
def test_review_context_is_concealed_from_others(world: World, saved: str, name: str) -> None:
    with pytest.raises(AppError) as error, world.db.transaction() as conn:
        review_context(conn, actor(world, name), saved)
    assert error.value.status_code == 404


def test_client_cannot_name_the_reviewer(world: World, saved: str) -> None:
    with world.db.transaction() as conn:
        context = review_context(conn, actor(world, "supervisor"), saved)
    payload = {
        "action": "NOTE",
        "statement_id": None,
        "text": "x",
        "reason": "",
        "expected_revision": 0,
        "idempotency_key": "k",
        "analysis_id": context.analysis_id,
        "reference_revision": 1,
        "reviewer_id": world.ids["other_supervisor"],
    }
    with pytest.raises(ReviewProblem, match="INVALID_FIELDS"):
        parse_review_command(payload)


# ---------------------------------------------------------------- delete


def add_review(world: World, session_id: str) -> None:
    with world.db.transaction() as conn:
        context = review_context(conn, actor(world, "supervisor"), session_id)
        conn.execute(
            "INSERT INTO reviews VALUES "
            "(?, ?, ?, 1, ?, 1, 'CORRECT', ?, 'text', 'reason', 0, 'k', 'f', NULL, 'test', ?)",
            (
                "review-1",
                session_id,
                context.analysis_id,
                world.ids["supervisor"],
                sorted(context.statement_ids)[0],
                datetime.now(UTC).isoformat(),
            ),
        )


def linked_counts(world: World, session_id: str) -> dict[str, int]:
    """Row counts for this session in every table that has a session_id column."""
    with world.db.connection() as conn:
        tables = [
            row["name"]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
            if any(c["name"] == "session_id" for c in conn.execute(f"PRAGMA table_info({row['name']})"))
        ]
        return {
            table: conn.execute(
                f"SELECT COUNT(*) FROM {table} WHERE session_id = ?", (session_id,)
            ).fetchone()[0]
            for table in tables
        }


def test_review_events_are_append_only(world: World, saved: str) -> None:
    add_review(world, saved)
    with pytest.raises(sqlite3.IntegrityError, match="append-only"), world.db.transaction() as conn:
        conn.execute("UPDATE reviews SET text = 'rewritten'")


def test_delete_leaves_zero_linked_rows_and_keeps_the_reference(world: World, saved: str) -> None:
    add_review(world, saved)
    before = linked_counts(world, saved)
    assert set(before) == {
        "sessions",
        "session_consents",
        "pose_sequences",
        "idempotency_keys",
        "analyses",
        "feedback_statements",
        "reviews",
        "audit_events",
    }
    assert all(count > 0 for count in before.values()), before

    response = world.client("trainee").delete(f"{API}/sessions/{saved}")
    assert response.status_code == 200
    assert response.json()["data"] == {"session_id": saved, "deleted": True}
    assert set(linked_counts(world, saved).values()) == {0}
    assert world.count("reference_revisions") == 1 and world.count("pose_sequences") == 1
    assert world.client("trainee").get(f"{API}/sessions/{saved}").status_code == 404
    with world.db.connection() as conn:
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []


def test_delete_only_touches_the_requested_session(world: World) -> None:
    reference = world.reference()
    first = world.session(reference)
    second = world.session(reference, key="create-2")
    world.analyse(first)
    world.analyse(second)
    kept = linked_counts(world, second)
    assert world.client("trainee").delete(f"{API}/sessions/{first}").status_code == 200
    assert linked_counts(world, second) == kept


@pytest.mark.parametrize("name", ["other_trainee", "supervisor", "other_supervisor", "evaluator"])
def test_only_the_owner_deletes(world: World, saved: str, name: str) -> None:
    assert world.client(name).delete(f"{API}/sessions/{saved}").status_code == 404
    assert world.count("sessions") == 1


def test_failed_delete_removes_nothing(world: World, saved: str, monkeypatch: pytest.MonkeyPatch) -> None:
    add_review(world, saved)
    before = linked_counts(world, saved)

    def broken(*_args, **_kwargs):
        raise sqlite3.OperationalError("disk full")

    monkeypatch.setattr(lifecycle, "record_audit", broken)
    with pytest.raises(sqlite3.OperationalError):
        lifecycle.delete(world.db, actor(world, "trainee"), saved)
    assert linked_counts(world, saved) == before


def test_deleted_id_cannot_be_saved_or_deleted_again(world: World, saved: str) -> None:
    client = world.client("trainee")
    assert client.delete(f"{API}/sessions/{saved}").status_code == 200
    assert client.delete(f"{API}/sessions/{saved}").status_code == 404
    assert save(world, saved).status_code == 404


# ---------------------------------------------------------------- limits


def test_oversized_body_is_rejected(world: World) -> None:
    session_id = world.session()
    response = world.client("trainee").post(
        f"{API}/sessions/{session_id}/analyse",
        content=b" " * (2 * 1024 * 1024 + 1),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"
    assert response.headers["x-request-id"]


def test_oversized_streamed_body_without_a_length_is_rejected(world: World) -> None:
    def chunks():
        for _ in range(33):
            yield b" " * 65_536

    response = world.client().post(
        f"{API}/auth/login", content=chunks(), headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 413


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (
            lambda frames: [{**frames[0], "frame_index": i, "t_ms": i, "landmarks": []} for i in range(1201)],
            "TOO_MANY_FRAMES",
        ),
        (lambda frames: [{**f, "t_ms": i * 400} for i, f in enumerate(frames)], "CAPTURE_TOO_LONG"),
        (
            lambda frames: [
                {**frames[0], "landmarks": [{**frames[0]["landmarks"][0], "id": i} for i in range(34)]}
            ],
            "TOO_MANY_LANDMARKS",
        ),
    ],
)
def test_sequence_bounds(world: World, change, reason: str) -> None:
    from tests.p1_support import sequence_json

    sequence = sequence_json(REFERENCE_ANGLES)
    sequence["frames"] = change(sequence["frames"])
    response = world.analyse(world.session(), sequence=sequence)
    assert response.status_code == 422
    assert reason in response.json()["error"]["details"]["reason_codes"]
    assert world.count("analyses") == 0


def test_malformed_body_is_a_structured_error(world: World) -> None:
    response = world.client("trainee").post(
        f"{API}/sessions", content=b"{not json", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_DATA"


# ---------------------------------------------------------------- restart


def test_saved_session_survives_a_restart(world: World, saved: str, settings: Settings) -> None:
    path = f"{API}/sessions/{saved}/analysis"
    before = world.client("trainee").get(path).json()["data"]
    with TestClient(create_app(settings)) as restarted:
        login = {"login": "trainee@example.test", "password": PASSWORD}
        assert restarted.post(f"{API}/auth/login", json=login).status_code == 200
        assert restarted.get(path).json()["data"] == before
        assert restarted.get(f"{API}/sessions").json()["data"][0]["status"] == "SAVED"
