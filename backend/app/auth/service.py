"""Accounts, assignments and cookie-session lookup. Identity is always derived here."""

from __future__ import annotations

import hashlib
import secrets
import sqlite3
import time
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

from app.auth.passwords import hash_password, verify_password
from app.db.connection import Database
from app.db.helpers import new_id, utc_now

Role = Literal["TRAINEE", "SUPERVISOR", "EVALUATOR"]


@dataclass(frozen=True)
class Actor:
    actor_id: str
    role: Role
    pseudonym: str


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@lru_cache(maxsize=1)
def _dummy_hash() -> str:
    return hash_password(secrets.token_urlsafe(16))


def normalise_login(login: str) -> str:
    return login.strip().lower()


def upsert_actor(conn: sqlite3.Connection, *, login: str, password: str, role: Role, pseudonym: str) -> str:
    """Create an account, or reset the password of the existing account with this login."""
    login = normalise_login(login)
    row = conn.execute("SELECT actor_id, role FROM actors WHERE login = ?", (login,)).fetchone()
    if row is not None:
        if row["role"] != role:
            raise ValueError(f"{login} already exists with a different role")
        conn.execute(
            "UPDATE actors SET password_hash = ? WHERE actor_id = ?",
            (hash_password(password), row["actor_id"]),
        )
        conn.execute("DELETE FROM auth_sessions WHERE actor_id = ?", (row["actor_id"],))
        return row["actor_id"]
    actor_id = new_id()
    conn.execute(
        "INSERT INTO actors (actor_id, login, role, pseudonym, password_hash, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (actor_id, login, role, pseudonym, hash_password(password), utc_now()),
    )
    return actor_id


def assign(conn: sqlite3.Connection, *, supervisor_id: str, trainee_id: str) -> None:
    roles = {
        row["actor_id"]: row["role"]
        for row in conn.execute(
            "SELECT actor_id, role FROM actors WHERE actor_id IN (?, ?)", (supervisor_id, trainee_id)
        )
    }
    if roles.get(supervisor_id) != "SUPERVISOR" or roles.get(trainee_id) != "TRAINEE":
        raise ValueError("an assignment links a SUPERVISOR to a TRAINEE")
    conn.execute(
        "INSERT OR IGNORE INTO assignments (supervisor_id, trainee_id, created_at) VALUES (?, ?, ?)",
        (supervisor_id, trainee_id, utc_now()),
    )


def is_assigned(conn: sqlite3.Connection, *, supervisor_id: str, trainee_id: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM assignments WHERE supervisor_id = ? AND trainee_id = ?", (supervisor_id, trainee_id)
    ).fetchone()
    return row is not None


def login(db: Database, login_name: str, password: str, ttl_seconds: int) -> tuple[str, Actor] | None:
    """Return ``(cookie_token, actor)``, or None for an unknown login or a wrong password."""
    with db.connection() as conn:
        row = conn.execute(
            "SELECT actor_id, role, pseudonym, password_hash FROM actors WHERE login = ?",
            (normalise_login(login_name),),
        ).fetchone()
    # Unknown logins still pay for one scrypt run, so timing does not reveal which logins exist.
    valid = verify_password(password, row["password_hash"] if row else _dummy_hash())
    if row is None or not valid:
        return None
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    with db.transaction() as conn:
        conn.execute("DELETE FROM auth_sessions WHERE expires_at <= ?", (now,))
        conn.execute(
            "INSERT INTO auth_sessions (token_hash, actor_id, expires_at) VALUES (?, ?, ?)",
            (_token_hash(token), row["actor_id"], now + ttl_seconds),
        )
    return token, Actor(row["actor_id"], row["role"], row["pseudonym"])


def resolve(db: Database, token: str) -> Actor | None:
    with db.connection() as conn:
        row = conn.execute(
            "SELECT a.actor_id, a.role, a.pseudonym FROM auth_sessions s "
            "JOIN actors a ON a.actor_id = s.actor_id "
            "WHERE s.token_hash = ? AND s.expires_at > ?",
            (_token_hash(token), int(time.time())),
        ).fetchone()
    return Actor(row["actor_id"], row["role"], row["pseudonym"]) if row else None


def logout(db: Database, token: str) -> None:
    with db.transaction() as conn:
        conn.execute("DELETE FROM auth_sessions WHERE token_hash = ?", (_token_hash(token),))
