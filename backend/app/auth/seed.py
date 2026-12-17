"""Create the three local demo accounts and assign the demo trainee to the demo supervisor.

Development only. No password is stored in the repository: pass one through
``REHAVERSE_SEED_PASSWORD`` or type it at the prompt. Running it again resets the
passwords of these three accounts and signs them out::

    cd backend
    python -m app.auth.seed
"""

from __future__ import annotations

import getpass
import os
import sys

from app.auth import service
from app.core.config import Settings, get_settings
from app.db import migrate
from app.db.connection import Database

# Same logins and names as frontend/src/features/auth/demoAccount.ts.
DEMO_ACCOUNTS: tuple[tuple[str, service.Role, str], ...] = (
    ("demo@rehaverse.local", "TRAINEE", "Demo User"),
    ("supervisor@rehaverse.local", "SUPERVISOR", "Demo Supervisor"),
    ("evaluator@rehaverse.local", "EVALUATOR", "Demo Evaluator"),
)
MIN_PASSWORD_LENGTH = 8


def seed(settings: Settings, password: str) -> list[str]:
    if settings.environment == "production":
        raise ValueError("demo accounts cannot be seeded when REHAVERSE_ENVIRONMENT=production")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"the password needs at least {MIN_PASSWORD_LENGTH} characters")
    db = Database(settings.database_path)
    migrate.apply_pending(db)
    ids: dict[str, str] = {}
    with db.transaction() as conn:
        for login, role, pseudonym in DEMO_ACCOUNTS:
            ids[role] = service.upsert_actor(
                conn, login=login, password=password, role=role, pseudonym=pseudonym
            )
        service.assign(conn, supervisor_id=ids["SUPERVISOR"], trainee_id=ids["TRAINEE"])
    return [login for login, _, _ in DEMO_ACCOUNTS]


def main() -> None:
    password = os.environ.get("REHAVERSE_SEED_PASSWORD") or getpass.getpass(
        "Password for the demo accounts: "
    )
    settings = get_settings()
    try:
        logins = seed(settings, password)
    except ValueError as exc:
        sys.exit(f"Not seeded: {exc}")
    print(f"Database: {settings.database_path}")
    print("Ready: " + ", ".join(logins))


if __name__ == "__main__":
    main()
