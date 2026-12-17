"""Minimal forward-only SQL migration runner. Owner: P1.

Migrations live in ``backend/migrations`` as ``NNNN_description.sql`` and are
applied in order inside a transaction, then recorded in ``schema_migrations``.
Applied migrations must never be edited; add a new file instead.

Usage::

    python -m app.db.migrate          # apply pending migrations
    python -m app.db.migrate --status # list applied / pending
"""

from __future__ import annotations

import argparse
import re
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from app.core.config import MIGRATIONS_DIR, get_settings
from app.db.connection import Database

_NAME = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    path: Path


def discover(directory: Path = MIGRATIONS_DIR) -> list[Migration]:
    migrations = []
    for path in sorted(directory.glob("*.sql")):
        match = _NAME.match(path.name)
        if not match:
            raise ValueError(f"Invalid migration file name: {path.name}")
        migrations.append(Migration(int(match.group(1)), path.stem, path))
    versions = [m.version for m in migrations]
    if len(versions) != len(set(versions)):
        raise ValueError("Duplicate migration version numbers")
    return migrations


def _ensure_table(db: Database) -> None:
    with db.connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version     INTEGER PRIMARY KEY,
                name        TEXT    NOT NULL,
                applied_at  TEXT    NOT NULL
            )
            """
        )


def applied_versions(db: Database) -> set[int]:
    _ensure_table(db)
    with db.connection() as conn:
        return {row["version"] for row in conn.execute("SELECT version FROM schema_migrations")}


def pending(db: Database, directory: Path = MIGRATIONS_DIR) -> list[Migration]:
    done = applied_versions(db)
    return [m for m in discover(directory) if m.version not in done]


def apply_pending(db: Database, directory: Path = MIGRATIONS_DIR) -> list[Migration]:
    applied: list[Migration] = []
    for migration in pending(db, directory):
        sql = migration.path.read_text(encoding="utf-8")
        with db.transaction() as conn:
            # executescript would COMMIT implicitly; run statements one by one instead.
            for statement in _split_statements(sql):
                conn.execute(statement)
            conn.execute(
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
                (migration.version, migration.name, datetime.now(UTC).isoformat()),
            )
        applied.append(migration)
    return applied


def _split_statements(sql: str) -> list[str]:
    """Split a script into statements, keeping ``CREATE TRIGGER ... BEGIN ...; END;`` whole."""
    lines = [line for line in sql.splitlines() if not line.strip().startswith("--")]
    statements: list[str] = []
    buffer = ""
    for line in lines:
        buffer += line + "\n"
        if sqlite3.complete_statement(buffer):
            statements.append(buffer.strip())
            buffer = ""
    if buffer.strip():
        raise ValueError("Migration ends with an incomplete SQL statement")
    return statements


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply RehaVerse SQLite migrations.")
    parser.add_argument("--status", action="store_true", help="show migration status only")
    args = parser.parse_args()

    settings = get_settings()
    db = Database(settings.database_path)
    if args.status:
        done = applied_versions(db)
        for m in discover():
            print(f"{'applied' if m.version in done else 'pending':8} {m.name}")
        return
    applied = apply_pending(db)
    print(f"Database: {settings.database_path}")
    print(f"Applied {len(applied)} migration(s)." if applied else "Database is up to date.")


if __name__ == "__main__":
    main()
