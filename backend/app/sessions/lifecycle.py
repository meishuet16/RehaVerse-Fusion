"""Save and delete. Both are owner-only and run in one transaction. Owner: P1."""

from __future__ import annotations

import logging
import sqlite3
from typing import Any

from app.auth.service import Actor
from app.core.shared_contract import shared
from app.db.connection import Database
from app.db.helpers import record_audit, utc_now
from app.sessions import consent
from app.sessions import service as sessions
from app.sessions.access import owned_session

logger = logging.getLogger("rehaverse.sessions")


def save(db: Database, actor: Actor, session_id: str) -> Any:
    """Commit a complete analysis to history. Nothing is recomputed; repeating it changes nothing."""
    with db.transaction() as conn:
        status = owned_session(conn, actor, session_id)["status"]
        if status == "ANALYSED":
            conn.execute(
                "UPDATE sessions SET status = 'SAVED', saved_at = ? WHERE session_id = ?",
                (utc_now(), session_id),
            )
            record_audit(conn, "SESSION_SAVED", actor_id=actor.actor_id, session_id=session_id)
            consent.grant(conn, actor, session_id)
        elif status != "SAVED":
            raise sessions.conflict("Only a complete, assessable analysis can be saved.")
        return sessions.view(conn, session_id)


def delete(db: Database, actor: Actor, session_id: str) -> Any:
    """Remove the session and every linked row, or nothing at all.

    Landmarks, the analysis, statements, review events, retry keys and the session's audit
    events go through ``ON DELETE CASCADE``. The shared reference stays. The receipt is built
    only after the transaction has committed.
    """
    with db.transaction() as conn:
        owned_session(conn, actor, session_id)
        conn.execute("PRAGMA secure_delete = ON")
        conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
        record_audit(conn, "SESSION_DELETED", actor_id=None)
    # Best effort: drop the pre-deletion pages from the write-ahead log as well.
    try:
        with db.connection() as conn:
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except sqlite3.Error as exc:
        logger.warning("wal_checkpoint_failed", extra={"error_type": type(exc).__name__})
    return shared.DeletionReceipt(session_id=session_id, deleted=True)
