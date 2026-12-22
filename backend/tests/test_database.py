from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.db import migrate
from app.db.connection import Database


def test_migrations_apply_once(database: Database) -> None:
    first = migrate.apply_pending(database)
    assert [m.version for m in first] == [1, 2, 3, 4, 5]
    assert migrate.apply_pending(database) == []
    assert migrate.pending(database) == []


def test_foreign_keys_enabled_on_every_connection(database: Database) -> None:
    with database.connection() as conn:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_foreign_keys_are_enforced(database: Database) -> None:
    with database.transaction() as conn:
        conn.execute("CREATE TABLE parent (id INTEGER PRIMARY KEY)")
        conn.execute("CREATE TABLE child (id INTEGER PRIMARY KEY, parent_id INTEGER REFERENCES parent(id))")
    with pytest.raises(sqlite3.IntegrityError), database.transaction() as conn:
        conn.execute("INSERT INTO child (parent_id) VALUES (42)")


def test_transaction_rolls_back_on_error(database: Database) -> None:
    migrate.apply_pending(database)
    with pytest.raises(RuntimeError), database.transaction() as conn:
        conn.execute("INSERT INTO app_metadata (key, value) VALUES ('temp', 'x')")
        raise RuntimeError("boom")
    with database.connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM app_metadata WHERE key = 'temp'").fetchone()[0] == 0


def test_initial_migration_records_contract_version(database: Database) -> None:
    migrate.apply_pending(database)
    with database.connection() as conn:
        row = conn.execute("SELECT value FROM app_metadata WHERE key = 'contract_schema_version'").fetchone()
    assert row["value"] == "1.0"


def test_migration_names_are_validated(tmp_path: Path) -> None:
    (tmp_path / "bad-name.sql").write_text("SELECT 1;")
    with pytest.raises(ValueError):
        migrate.discover(tmp_path)


def test_database_location_is_configurable(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "custom.db"
    migrate.apply_pending(Database(target))
    assert target.exists()


def test_incomplete_migration_statement_is_rejected(database: Database, tmp_path: Path) -> None:
    directory = tmp_path / "migrations"
    directory.mkdir()
    (directory / "0001_broken.sql").write_text("CREATE TABLE half (id INTEGER PRIMARY KEY")
    with pytest.raises(ValueError, match="incomplete"):
        migrate.apply_pending(database, directory)
