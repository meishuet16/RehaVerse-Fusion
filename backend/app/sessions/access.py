"""Server-side session authorisation facts. Owner: P1.

Every session-scoped route resolves the resource through here. An inaccessible session and a
missing one produce the same 404 (decision D-08). ``review_context`` is the handoff to P4.
"""

from __future__ import annotations

import sqlite3

from app.auth.service import Actor, is_assigned
from app.core.errors import AppError
from app.review.domain import ReviewContext


def not_found() -> AppError:
    return AppError("NOT_FOUND", "The requested resource was not found.", status_code=404)


def owned_session(conn: sqlite3.Connection, actor: Actor, session_id: str) -> sqlite3.Row:
    """The session, only for the trainee who owns it."""
    row = conn.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,)).fetchone()
    if row is None or actor.role != "TRAINEE" or row["trainee_id"] != actor.actor_id:
        raise not_found()
    return row


def readable_session(conn: sqlite3.Connection, actor: Actor, session_id: str) -> sqlite3.Row:
    """The session, for its owner or for an assigned supervisor once it is saved."""
    row = conn.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,)).fetchone()
    if row is None:
        raise not_found()
    owner = actor.role == "TRAINEE" and row["trainee_id"] == actor.actor_id
    reviewer = (
        actor.role == "SUPERVISOR"
        and row["status"] == "SAVED"
        and is_assigned(conn, supervisor_id=actor.actor_id, trainee_id=row["trainee_id"])
    )
    if not (owner or reviewer):
        raise not_found()
    return row


def review_context(conn: sqlite3.Connection, actor: Actor, session_id: str) -> ReviewContext:
    """Build P4's ``ReviewContext`` from stored facts.

    Call it inside ``Database.transaction()`` together with the history read and the append, so
    access, revision and write are checked atomically. A trainee owner gets a context too;
    ``app.review.domain.plan_review`` is what denies them the write.
    """
    row = readable_session(conn, actor, session_id)
    analysis = conn.execute("SELECT analysis_id FROM analyses WHERE session_id = ?", (session_id,)).fetchone()
    if analysis is None:
        raise AppError("CONFLICT", "This session has not been analysed.", status_code=409)
    revision = conn.execute("SELECT COUNT(*) FROM reviews WHERE session_id = ?", (session_id,)).fetchone()[0]
    statements = conn.execute(
        "SELECT statement_id FROM feedback_statements WHERE session_id = ?", (session_id,)
    ).fetchall()
    return ReviewContext(
        session_id=session_id,
        analysis_id=analysis["analysis_id"],
        reference_revision=row["reference_revision"],
        revision=revision,
        saved=row["status"] == "SAVED",
        actor_id=actor.actor_id,
        role=actor.role,
        assigned=actor.role == "SUPERVISOR",
        statement_ids=frozenset(s["statement_id"] for s in statements),
        owner_id=row["trainee_id"],
        analysis_session_id=session_id,
        analysis_reference_revision=row["reference_revision"],
    )
