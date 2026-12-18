"""Session creation and owner/reviewer-scoped reads. Owner: P1."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from typing import Any

from app.auth.service import Actor
from app.core.errors import AppError
from app.core.shared_contract import shared
from app.db.connection import Database
from app.db.helpers import new_id, utc_now
from app.references import service as references
from app.sessions.access import not_found, readable_session


def conflict(message: str) -> AppError:
    return AppError("CONFLICT", message, status_code=409)


def body_hash(body: Any) -> str:
    canonical = json.dumps(body.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def replayed_session_id(
    conn: sqlite3.Connection, actor: Actor, operation: str, resource: str, key: str, digest: str
) -> str | None:
    """The session committed earlier under this retry key, or None. A changed body conflicts."""
    row = conn.execute(
        "SELECT body_hash, session_id FROM idempotency_keys "
        "WHERE actor_id = ? AND operation = ? AND resource = ? AND key = ?",
        (actor.actor_id, operation, resource, key),
    ).fetchone()
    if row is None:
        return None
    if row["body_hash"] != digest:
        raise conflict("This idempotency key was already used with a different request.")
    return row["session_id"]


def remember_key(
    conn: sqlite3.Connection,
    actor: Actor,
    operation: str,
    resource: str,
    key: str,
    digest: str,
    session_id: str,
) -> None:
    conn.execute(
        "INSERT INTO idempotency_keys "
        "(actor_id, operation, resource, key, body_hash, session_id, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (actor.actor_id, operation, resource, key, digest, session_id, utc_now()),
    )


def _created(row: sqlite3.Row) -> Any:
    return shared.SessionCreated(
        session_id=row["session_id"],
        reference_id=row["reference_id"],
        reference_revision=row["reference_revision"],
        exercise_id=row["exercise_id"],
        status="CREATED",
        created_at=row["created_at"],
    )


def create(db: Database, actor: Actor, body: Any) -> Any:
    if actor.role != "TRAINEE":
        raise references.forbidden()
    digest = body_hash(body)
    key = body.idempotency_key
    with db.transaction() as conn:
        session_id = replayed_session_id(conn, actor, "session.create", "", key, digest)
        if session_id is None:
            reference = references.load(conn, body.reference_id, body.reference_revision)
            if reference is None or reference.approval_status == "DRAFT":
                raise not_found()
            if (
                reference.approval_status != "APPROVED"
                or references.latest_approved_revision(conn, body.reference_id) != body.reference_revision
            ):
                raise conflict("The reference revision is no longer current. Refresh and select it again.")
            if reference.exercise_id != body.exercise_id:
                raise AppError(
                    "INVALID_DATA",
                    "The reference belongs to a different exercise.",
                    status_code=422,
                    details={"reason_codes": ["EXERCISE_MISMATCH"]},
                )
            session_id = new_id()
            conn.execute(
                "INSERT INTO sessions "
                "(session_id, trainee_id, reference_id, reference_revision, exercise_id, "
                "status, created_at) VALUES (?, ?, ?, ?, ?, 'CREATED', ?)",
                (
                    session_id,
                    actor.actor_id,
                    body.reference_id,
                    body.reference_revision,
                    body.exercise_id,
                    utc_now(),
                ),
            )
            remember_key(conn, actor, "session.create", "", key, digest, session_id)
        row = conn.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,)).fetchone()
    return _created(row)


_VIEW_SELECT = "SELECT s.*, a.analysis_id FROM sessions s JOIN analyses a ON a.session_id = s.session_id "


def _view(row: sqlite3.Row) -> Any:
    return shared.SessionView(
        binding=shared.Binding(
            session_id=row["session_id"],
            analysis_id=row["analysis_id"],
            reference_id=row["reference_id"],
            reference_revision=row["reference_revision"],
            exercise_id=row["exercise_id"],
        ),
        status=row["status"],
        created_at=row["created_at"],
    )


def view(conn: sqlite3.Connection, session_id: str) -> Any:
    row = conn.execute(_VIEW_SELECT + "WHERE s.session_id = ?", (session_id,)).fetchone()
    if row is None:
        raise conflict("This session has not been analysed yet.")
    return _view(row)


def list_sessions(db: Database, actor: Actor) -> list[Any]:
    """Analysed sessions: a trainee's own, or the saved sessions of a supervisor's trainees."""
    if actor.role == "TRAINEE":
        where = "WHERE s.trainee_id = ? "
    elif actor.role == "SUPERVISOR":
        where = (
            "WHERE s.status = 'SAVED' AND s.trainee_id IN "
            "(SELECT trainee_id FROM assignments WHERE supervisor_id = ?) "
        )
    else:
        raise references.forbidden()
    with db.connection() as conn:
        rows = conn.execute(
            _VIEW_SELECT + where + "ORDER BY s.created_at DESC, s.session_id", (actor.actor_id,)
        ).fetchall()
    return [_view(row) for row in rows]


def detail(db: Database, actor: Actor, session_id: str) -> Any:
    with db.connection() as conn:
        readable_session(conn, actor, session_id)
        return view(conn, session_id)
