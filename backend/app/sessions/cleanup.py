"""Retention clean-up command. Owner: P1.

    cd backend
    python -m app.sessions.cleanup            # dry run: only reports what would be removed
    python -m app.sessions.cleanup --apply    # really deletes

Removes unsaved attempts past ``unsaved_session_hours``, saved sessions past ``retention_days``
(spec S-N03: within 30 days after assessment) and audit events past ``audit_retention_days``.
Deletion uses the same cascade as a trainee's own delete, so landmarks, analyses, statements,
reviews and retry keys go with the session. Output is counts only, never ids or names.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime

from app.core.config import Settings, get_settings
from app.db import migrate
from app.db.connection import Database
from app.sessions import retention


def run(settings: Settings, *, apply: bool, now: datetime | None = None) -> dict[str, object]:
    db = Database(settings.database_path)
    migrate.apply_pending(db)
    now = now or datetime.now(UTC)
    dry = not apply
    return {
        "mode": "APPLY" if apply else "DRY_RUN",
        "unsaved_sessions": retention.purge_unsaved(db, settings.unsaved_session_hours, now, dry_run=dry),
        "saved_sessions": retention.purge_saved(db, settings.retention_days, now, dry_run=dry),
        "audit_events": retention.purge_audit(db, settings.audit_retention_days, now, dry_run=dry),
        "unsaved_after_hours": settings.unsaved_session_hours,
        "saved_after_days": settings.retention_days,
        "audit_after_days": settings.audit_retention_days,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--apply", action="store_true", help="delete; without it nothing changes")
    args = parser.parse_args(argv)
    report = run(get_settings(), apply=args.apply)
    json.dump(report, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
