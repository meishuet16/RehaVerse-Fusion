"""Consent to saved replay and supervisor review (issue #49). Owner: P1.

Saving an attempt is the trainee's explicit act that lets them and their assigned supervisor replay
and review that one attempt. It is stored per session and can be withdrawn by the trainee at any
time; a withdrawn consent closes replay and review at once and is never restored by saving again.
A label on a stored sequence (such as ``APPROVED_RECORDING``) is not consent and is never read here.
"""

from __future__ import annotations

import sqlite3
from typing import Any

from pydantic import BaseModel

from app.auth.service import Actor
from app.core.errors import AppError
from app.db.connection import Database
from app.db.helpers import record_audit, utc_now
from app.sessions.access import owned_session

CONSENT_VERSION = "replay-review-consent-v1"


class ConsentView(BaseModel):
    session_id: str
    consent_version: str
    granted_at: str
    revoked_at: str | None
    active: bool


def grant(conn: sqlite3.Connection, actor: Actor, session_id: str) -> None:
    """Record consent for a session being saved. A repeated save changes nothing, even after revoking."""
    cursor = conn.execute(
        "INSERT OR IGNORE INTO session_consents (session_id, consent_version, granted_by, granted_at) "
        "VALUES (?, ?, ?, ?)",
        (session_id, CONSENT_VERSION, actor.actor_id, utc_now()),
    )
    if cursor.rowcount:
        record_audit(conn, "CONSENT_GRANTED", actor_id=actor.actor_id, session_id=session_id)


def _view(row: sqlite3.Row) -> ConsentView:
    return ConsentView(
        session_id=row["session_id"],
        consent_version=row["consent_version"],
        granted_at=row["granted_at"],
        revoked_at=row["revoked_at"],
        active=row["revoked_at"] is None,
    )


def _row(conn: sqlite3.Connection, session_id: str) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM session_consents WHERE session_id = ?", (session_id,)).fetchone()
    if row is None:
        raise AppError("NOT_FOUND", "No consent is recorded for this session.", status_code=404)
    return row


def get(db: Database, actor: Actor, session_id: str) -> ConsentView:
    with db.connection() as conn:
        owned_session(conn, actor, session_id)
        return _view(_row(conn, session_id))


def revoke(db: Database, actor: Actor, session_id: str) -> ConsentView:
    """Withdraw consent. Repeating it keeps the first withdrawal time."""
    with db.transaction() as conn:
        owned_session(conn, actor, session_id)
        row = _row(conn, session_id)
        if row["revoked_at"] is None:
            conn.execute(
                "UPDATE session_consents SET revoked_at = ? WHERE session_id = ?", (utc_now(), session_id)
            )
            record_audit(conn, "CONSENT_REVOKED", actor_id=actor.actor_id, session_id=session_id)
        return _view(_row(conn, session_id))


def is_active(conn: sqlite3.Connection, session_id: str) -> bool:
    """True only for a SAVED session whose consent exists and has not been withdrawn."""
    row = conn.execute(
        "SELECT 1 FROM sessions s JOIN session_consents c ON c.session_id = s.session_id "
        "WHERE s.session_id = ? AND s.status = 'SAVED' AND c.revoked_at IS NULL",
        (session_id,),
    ).fetchone()
    return row is not None


def provenance_verifier(database: Database):
    """The ``ProvenanceVerifier`` for P4's review backend.

    True only when consent is active and the stored analysis is bound to this exact session and
    reference revision. The reference being approved is checked by the review backend itself.
    """

    def verify(session_id: str, reference_id: str, revision: int, analysis: Any) -> bool:
        binding = analysis.binding
        if (
            binding.session_id != session_id
            or binding.reference_id != reference_id
            or binding.reference_revision != revision
        ):
            return False
        with database.connection() as conn:
            row = conn.execute(
                "SELECT reference_id, reference_revision FROM sessions WHERE session_id = ?", (session_id,)
            ).fetchone()
            return (
                row is not None
                and row["reference_id"] == reference_id
                and row["reference_revision"] == revision
                and is_active(conn, session_id)
            )

    return verify
