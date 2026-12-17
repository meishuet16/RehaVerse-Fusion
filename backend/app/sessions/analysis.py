"""Persists the immutable analysis snapshot and serves it back. Owner: P1."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from pydantic import BaseModel

from app.auth.service import Actor, is_assigned
from app.core.shared_contract import shared
from app.db.connection import Database
from app.db.helpers import new_id, record_audit, utc_now
from app.references import sequences
from app.references import service as references
from app.replay.saved_read_policy import SavedReplayFacts, check_saved_replay_read
from app.sessions import orchestrator
from app.sessions import service as sessions
from app.sessions.access import not_found, owned_session, readable_session

_OPERATION = "session.analyse"


def _ready_reference(conn: sqlite3.Connection, row: sqlite3.Row, body: Any) -> references.StoredReference:
    if row["status"] != "CREATED":
        raise sessions.conflict("This session was already analysed. Start a new session to retake.")
    if (body.reference_id, body.reference_revision, body.exercise_id) != (
        row["reference_id"],
        row["reference_revision"],
        row["exercise_id"],
    ):
        raise sessions.conflict("The submission does not match the reference this session was created with.")
    reference = references.load(conn, row["reference_id"], row["reference_revision"])
    if reference is None or reference.approval_status != "APPROVED":
        raise sessions.conflict("The reference revision is no longer approved.")
    return reference


def analyse(db: Database, actor: Actor, session_id: str, body: Any) -> Any:
    digest = sessions.body_hash(body)
    key = body.idempotency_key
    with db.connection() as conn:
        row = owned_session(conn, actor, session_id)
        if sessions.replayed_session_id(conn, actor, _OPERATION, session_id, key, digest):
            return sessions.view(conn, session_id)
        reference = _ready_reference(conn, row, body)

    # Numerical work runs outside the write lock. Everything it relied on is rechecked below.
    orchestrator.check_submission(reference, body.attempt)
    outcome = orchestrator.analyse(session_id, reference, body.attempt)

    with db.transaction() as conn:
        row = owned_session(conn, actor, session_id)
        if sessions.replayed_session_id(conn, actor, _OPERATION, session_id, key, digest):
            return sessions.view(conn, session_id)
        _ready_reference(conn, row, body)
        _store(conn, outcome, body.attempt)
        sessions.remember_key(conn, actor, _OPERATION, session_id, key, digest, session_id)
        record_audit(conn, "SESSION_ANALYSED", actor_id=actor.actor_id, session_id=session_id)
        return sessions.view(conn, session_id)


def _store(conn: sqlite3.Connection, outcome: orchestrator.Outcome, attempt: Any) -> None:
    binding = outcome.view.binding
    conn.execute(
        "INSERT INTO pose_sequences (sequence_id, session_id, data) VALUES (?, ?, ?)",
        (new_id(), binding.session_id, sequences.dump(attempt)),
    )
    counts = outcome.summary["attempt_quality"]
    conn.execute(
        "INSERT INTO analyses "
        "(analysis_id, session_id, status, usable_count, total_count, summary, snapshot, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            binding.analysis_id,
            binding.session_id,
            outcome.status,
            counts["usable_count"],
            counts["total_count"],
            json.dumps(outcome.summary, allow_nan=False),
            # Landmarks already live in pose_sequences; the snapshot holds everything else.
            outcome.view.model_dump_json(exclude={"reference", "attempt"}),
            utc_now(),
        ),
    )
    conn.executemany(
        "INSERT INTO feedback_statements "
        "(statement_id, session_id, analysis_id, position, source, text, source_refs, uncertainty) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                statement.statement_id,
                binding.session_id,
                binding.analysis_id,
                position,
                statement.source,
                statement.text,
                json.dumps([ref.model_dump() for ref in statement.source_refs]),
                statement.uncertainty,
            )
            for position, statement in enumerate(outcome.view.statements)
        ],
    )
    conn.execute("UPDATE sessions SET status = ? WHERE session_id = ?", (outcome.status, binding.session_id))


class QualitySummary(BaseModel):
    status: str
    reason_codes: list[str]
    usable_count: int
    total_count: int
    usable_ratio: float | None
    config_version: str


class AnalysisSummary(BaseModel):
    """What a result screen needs, without landmarks. Includes why an attempt was not assessed."""

    session_id: str
    analysis_id: str
    status: str
    input_source: str
    reason_codes: list[str]
    reference_quality: QualitySummary
    attempt_quality: QualitySummary
    priority: str | None
    trunk_lean_abs_deg: float | None
    reference_trunk_lean_deg: float | None
    trunk_lean_rel_deg: float | None
    statements: list[shared.Statement]
    created_at: str
    saved_at: str | None


def summary(db: Database, actor: Actor, session_id: str) -> AnalysisSummary:
    with db.connection() as conn:
        session = readable_session(conn, actor, session_id)
        row = conn.execute("SELECT * FROM analyses WHERE session_id = ?", (session_id,)).fetchone()
    if row is None:
        raise sessions.conflict("This session has not been analysed yet.")
    snapshot = json.loads(row["snapshot"])
    return AnalysisSummary(
        **json.loads(row["summary"]),
        session_id=session_id,
        analysis_id=row["analysis_id"],
        status=session["status"],
        priority=snapshot["priority"],
        trunk_lean_abs_deg=snapshot["trunk_lean_abs_deg"],
        trunk_lean_rel_deg=snapshot["trunk_lean_rel_deg"],
        statements=snapshot["statements"],
        created_at=row["created_at"],
        saved_at=session["saved_at"],
    )


def replay(db: Database, actor: Actor, session_id: str) -> Any:
    """The full stored ``AnalysisView``, only for a saved session. Nothing is recomputed."""
    with db.connection() as conn:
        session = readable_session(conn, actor, session_id)
        row = conn.execute("SELECT * FROM analyses WHERE session_id = ?", (session_id,)).fetchone()
        if row is None:
            raise sessions.conflict("This session has not been analysed yet.")
        snapshot = json.loads(row["snapshot"])
        reference = references.load(conn, session["reference_id"], session["reference_revision"])
        attempt = conn.execute(
            "SELECT data FROM pose_sequences WHERE session_id = ?", (session_id,)
        ).fetchone()
        decision = check_saved_replay_read(
            SavedReplayFacts(
                actor_id=actor.actor_id,
                role=actor.role,
                owner_id=session["trainee_id"],
                assigned=actor.role == "SUPERVISOR"
                and is_assigned(conn, supervisor_id=actor.actor_id, trainee_id=session["trainee_id"]),
                session_id=session_id,
                session_status=session["status"],
                analysis_id=row["analysis_id"],
                analysis_session_id=snapshot["binding"]["session_id"],
                analysis_status="COMPLETE" if row["status"] == "ANALYSED" else row["status"],
                reference_id=session["reference_id"],
                reference_revision=session["reference_revision"],
                analysis_reference_id=snapshot["binding"]["reference_id"],
                analysis_reference_revision=snapshot["binding"]["reference_revision"],
                reference_available=reference is not None,
                quality_status=snapshot["attempt_quality"]["status"],
            )
        )
    if decision.status != "READY":
        if "DENIED" in decision.reason_codes:
            raise not_found()
        raise sessions.conflict("Replay is only available for a saved, complete analysis.")
    assert reference is not None and attempt is not None
    return shared.AnalysisView.model_validate(
        {**snapshot, "reference": reference.sequence, "attempt": sequences.load(attempt["data"])}
    )
