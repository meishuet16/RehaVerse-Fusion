"""Removes attempts the trainee never saved. Owner: P1.

A session that stays CREATED, ANALYSED, UNASSESSABLE or ANALYSIS_INCOMPLETE was never committed to
history, so it is deleted after ``unsaved_session_hours``. Saved sessions are not touched here.
Deletion uses the same cascade as the trainee's own delete, and is audited without any payload.
"""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from contextlib import suppress
from datetime import UTC, datetime, timedelta

from app.db.connection import Database
from app.db.helpers import record_audit

logger = logging.getLogger("rehaverse.retention")


def _cutoff(now: datetime | None, delta: timedelta) -> str:
    return ((now or datetime.now(UTC)) - delta).isoformat(timespec="milliseconds")


def _checkpoint(db: Database) -> None:
    # Best effort: drop the pre-deletion pages from the write-ahead log as well.
    try:
        with db.connection() as conn:
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except sqlite3.Error as exc:
        logger.warning("wal_checkpoint_failed", extra={"error_type": type(exc).__name__})


def _purge_sessions(db: Database, where: str, cutoff: str, action: str, dry_run: bool) -> int:
    with db.transaction() as conn:
        ids = [
            row["session_id"]
            for row in conn.execute(f"SELECT session_id FROM sessions WHERE {where}", (cutoff,))  # noqa: S608
        ]
        if dry_run:
            return len(ids)
        conn.execute("PRAGMA secure_delete = ON")
        for session_id in ids:
            conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            record_audit(conn, action, actor_id=None)
    if ids:
        _checkpoint(db)
    return len(ids)


def purge_unsaved(
    db: Database, max_age_hours: int, now: datetime | None = None, *, dry_run: bool = False
) -> int:
    """Delete unsaved sessions older than the limit. Returns how many were (or would be) removed."""
    return _purge_sessions(
        db,
        "status <> 'SAVED' AND created_at < ?",
        _cutoff(now, timedelta(hours=max_age_hours)),
        "SESSION_EXPIRED",
        dry_run,
    )


def purge_saved(
    db: Database, retention_days: int, now: datetime | None = None, *, dry_run: bool = False
) -> int:
    """Delete saved sessions assessed more than ``retention_days`` ago (spec S-N03: within 30 days)."""
    return _purge_sessions(
        db,
        "status = 'SAVED' AND created_at < ?",
        _cutoff(now, timedelta(days=retention_days)),
        "SESSION_RETENTION_EXPIRED",
        dry_run,
    )


def purge_audit(
    db: Database, retention_days: int, now: datetime | None = None, *, dry_run: bool = False
) -> int:
    """Delete audit events older than the audit retention period. Events carry no personal payload."""
    cutoff = _cutoff(now, timedelta(days=retention_days))
    with db.transaction() as conn:
        count = conn.execute("SELECT COUNT(*) FROM audit_events WHERE created_at < ?", (cutoff,)).fetchone()[
            0
        ]
        if not dry_run:
            conn.execute("DELETE FROM audit_events WHERE created_at < ?", (cutoff,))
    return int(count)


async def sweep_forever(db: Database, max_age_hours: int, every_minutes: int) -> None:
    """Runs the purge now and then every ``every_minutes`` until cancelled."""
    while True:
        try:
            removed = await asyncio.to_thread(purge_unsaved, db, max_age_hours)
            if removed:
                logger.info("unsaved_sessions_expired", extra={"count": removed})
        except Exception:  # noqa: BLE001 - one failed sweep must not stop the next
            logger.exception("retention_sweep_failed")
        await asyncio.sleep(every_minutes * 60)


async def stop(task: asyncio.Task[None]) -> None:
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task
