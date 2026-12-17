"""Small persistence helpers shared by P1 services and available to P4. Owner: P1."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime


def new_id() -> str:
    """Opaque server-issued identifier."""
    return str(uuid.uuid4())


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def record_audit(
    conn: sqlite3.Connection, action: str, *, actor_id: str | None, session_id: str | None = None
) -> None:
    """Append an audit event inside the caller's transaction. Never pass personal payloads."""
    conn.execute(
        "INSERT INTO audit_events (event_id, actor_id, session_id, action, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (new_id(), actor_id, session_id, action, utc_now()),
    )
