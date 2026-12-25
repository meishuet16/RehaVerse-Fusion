"""Unsaved attempts expire after 24 hours; saved history after 30 days from its analysis."""

from __future__ import annotations

import time
from datetime import UTC, datetime, timedelta

import pytest

from app.core.config import Settings
from app.sessions.retention import purge_unsaved
from tests.p1_support import API, World


@pytest.fixture
def world(settings: Settings) -> World:
    return World(settings)


def backdate(world: World, session_id: str, hours: float) -> None:
    created = (datetime.now(UTC) - timedelta(hours=hours)).isoformat(timespec="milliseconds")
    with world.db.transaction() as conn:
        conn.execute("UPDATE sessions SET created_at = ? WHERE session_id = ?", (created, session_id))


def test_old_unsaved_sessions_are_deleted_with_everything_linked(world: World) -> None:
    reference = world.reference()
    old = world.session(reference, key="old")
    assert world.analyse(old).status_code == 200
    backdate(world, old, 25)
    assert purge_unsaved(world.db, 24) == 1
    assert world.count("sessions") == 0
    assert world.count("analyses") == 0
    # Only the attempt's landmark sequence goes; the reference's own sequence stays.
    with world.db.connection() as conn:
        assert (
            conn.execute("SELECT COUNT(*) FROM pose_sequences WHERE session_id IS NOT NULL").fetchone()[0]
            == 0
        )
        assert (
            conn.execute("SELECT COUNT(*) FROM pose_sequences WHERE reference_id IS NOT NULL").fetchone()[0]
            == 1
        )
        assert (
            conn.execute("SELECT COUNT(*) FROM audit_events WHERE action = 'SESSION_EXPIRED'").fetchone()[0]
            == 1
        )
    assert world.client("trainee").get(f"{API}/sessions/{old}").status_code == 404


def test_recent_unsaved_sessions_are_kept(world: World) -> None:
    session = world.session(key="recent")
    backdate(world, session, 23)
    assert purge_unsaved(world.db, 24) == 0
    assert world.count("sessions") == 1


def test_saved_sessions_are_never_expired_by_the_sweep(world: World) -> None:
    reference = world.reference()
    kept = world.session(reference, key="kept")
    assert world.analyse(kept).json()["data"]["status"] == "ANALYSED"
    assert world.client("trainee").post(f"{API}/sessions/{kept}/save").status_code == 200
    backdate(world, kept, 24 * 10)
    assert purge_unsaved(world.db, 24) == 0
    assert world.count("sessions") == 1


def test_rejected_and_never_analysed_attempts_also_expire(world: World) -> None:
    reference = world.reference()
    created_only = world.session(reference, key="created")
    rejected = world.session(reference, key="rejected")
    assert (
        world.analyse(rejected, invalid=set(range(106)), key="a").json()["data"]["status"] == "UNASSESSABLE"
    )
    for session in (created_only, rejected):
        backdate(world, session, 30)
    assert purge_unsaved(world.db, 24) == 2


def backdate_analysis(world: World, session_id: str, days: float) -> None:
    ts = (datetime.now(UTC) - timedelta(days=days)).isoformat(timespec="milliseconds")
    with world.db.transaction() as conn:
        conn.execute("DROP TRIGGER IF EXISTS analyses_immutable")
        conn.execute("UPDATE analyses SET created_at = ? WHERE session_id = ?", (ts, session_id))


def test_saved_retention_counts_from_the_analysis_not_session_creation(world: World) -> None:
    from app.sessions.retention import purge_saved

    session = world.session(key="late")
    assert world.analyse(session).json()["data"]["status"] == "ANALYSED"
    world.client("trainee").post(f"{API}/sessions/{session}/save")
    backdate(world, session, 24 * 40)  # session created long ago, assessed only now
    assert purge_saved(world.db, 30) == 0
    backdate_analysis(world, session, 31)
    assert purge_saved(world.db, 30) == 1


def test_startup_sweep_also_purges_expired_saved_sessions(settings: Settings) -> None:
    world = World(settings)
    session = world.session(key="old-saved")
    assert world.analyse(session).json()["data"]["status"] == "ANALYSED"
    world.client("trainee").post(f"{API}/sessions/{session}/save")
    backdate_analysis(world, session, 31)
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app(settings)):
        for _ in range(50):  # the sweep runs in the background right after startup
            if world.count("sessions") == 0:
                break
            time.sleep(0.1)
    assert world.count("sessions") == 0


def test_startup_sweep_runs_with_the_app(settings: Settings) -> None:
    world = World(settings)
    stale = world.session(key="stale")
    backdate(world, stale, 48)
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app(settings)):
        pass
    assert world.count("sessions") == 0


def audit_actions(world: World) -> list[str]:
    with world.db.connection() as conn:
        return [r[0] for r in conn.execute("SELECT action FROM audit_events ORDER BY rowid")]


def test_saved_sessions_expire_after_the_retention_period(world: World) -> None:
    from app.sessions.retention import purge_saved

    session = world.session(key="saved")
    assert world.analyse(session).json()["data"]["status"] == "ANALYSED"
    world.client("trainee").post(f"{API}/sessions/{session}/save")
    backdate_analysis(world, session, 29)
    assert purge_saved(world.db, 30) == 0
    backdate_analysis(world, session, 31)
    assert purge_saved(world.db, 30) == 1
    assert world.count("sessions") == 0
    assert world.count("analyses") == 0


def test_cleanup_command_is_a_dry_run_unless_applied(world: World, settings: Settings) -> None:
    from app.sessions import cleanup

    session = world.session(key="old")
    backdate(world, session, 48)
    dry = cleanup.run(settings, apply=False)
    assert dry["mode"] == "DRY_RUN"
    assert dry["unsaved_sessions"] == 1
    assert world.count("sessions") == 1
    real = cleanup.run(settings, apply=True)
    assert real["mode"] == "APPLY"
    assert real["unsaved_sessions"] == 1
    assert world.count("sessions") == 0
    assert "SESSION_EXPIRED" in audit_actions(world)


def test_old_audit_events_are_removed_and_recent_ones_kept(world: World) -> None:
    from app.sessions.retention import purge_audit

    session = world.session(key="x")
    world.analyse(session)
    world.client("trainee").post(f"{API}/sessions/{session}/save")
    with world.db.transaction() as conn:
        conn.execute(
            "INSERT INTO audit_events (event_id, actor_id, session_id, action, created_at) "
            "VALUES ('old', NULL, NULL, 'OLD', '2020-01-01T00:00:00.000+00:00')"
        )
    assert purge_audit(world.db, 180, dry_run=True) == 1
    assert purge_audit(world.db, 180) == 1
    assert "OLD" not in audit_actions(world)
    assert "SESSION_SAVED" in audit_actions(world)


def test_deleting_a_session_leaves_no_trace_of_its_landmarks(world: World) -> None:
    session = world.session(key="del")
    world.analyse(session)
    assert world.client("trainee").delete(f"{API}/sessions/{session}").status_code == 200
    for table in ("sessions", "analyses", "feedback_statements", "idempotency_keys"):
        assert world.count(table) == 0, table
    with world.db.connection() as conn:
        assert (
            conn.execute("SELECT COUNT(*) FROM pose_sequences WHERE session_id IS NOT NULL").fetchone()[0]
            == 0
        )
        assert (
            conn.execute("SELECT COUNT(*) FROM audit_events WHERE session_id IS NOT NULL").fetchone()[0] == 0
        )
