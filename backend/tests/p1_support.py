"""Synthetic landmark inputs and signed-in clients for the P1 API tests.

Angle series come from ``fixtures/synthetic/``; landmark geometry is built with P3's
existing synthetic helper. Nothing here is camera or participant data.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.auth import service as auth
from app.core.config import Settings
from app.db import migrate
from app.db.connection import Database
from app.main import create_app
from tests.test_perception import _pose_sequence

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "synthetic"
PASSWORD = "synthetic-test-password"
UP = [0.0, -1.0, 0.0]
EXERCISE = "FORWARD_ARM_RAISE"
API = "/api/v1"


def fixture_angles(name: str) -> list[float]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))["angles_deg"]


def sequence_json(angles: list[float], *, invalid: set[int] | None = None) -> dict[str, Any]:
    pose = _pose_sequence(angles, invalid_indices=invalid)
    return {
        "schema_version": "1.0",
        "source": "SYNTHETIC",
        "coordinate_space": "WORLD_M",
        "pipeline_version": "synthetic-v1",
        "framing_revision": "synthetic-v1",
        "coordinate_version": "synthetic-v1",
        "frames": [frame.model_dump(mode="json") for frame in pose.frames],
    }


REFERENCE_ANGLES = fixture_angles("angle_reference_61.json")
PAUSED_ANGLES = fixture_angles("angle_paused_106.json")


class World:
    """One app and database with two trainees, two supervisors and an evaluator.

    ``supervisor`` is assigned to ``trainee``. ``other_supervisor`` is assigned to nobody.
    """

    ACCOUNTS = {
        "trainee": "TRAINEE",
        "other_trainee": "TRAINEE",
        "supervisor": "SUPERVISOR",
        "other_supervisor": "SUPERVISOR",
        "evaluator": "EVALUATOR",
    }

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.db = Database(settings.database_path)
        migrate.apply_pending(self.db)
        with self.db.transaction() as conn:
            self.ids = {
                name: auth.upsert_actor(
                    conn, login=f"{name}@example.test", password=PASSWORD, role=role, pseudonym=name
                )
                for name, role in self.ACCOUNTS.items()
            }
            auth.assign(conn, supervisor_id=self.ids["supervisor"], trainee_id=self.ids["trainee"])
        self.app = create_app(settings)
        self._clients: dict[str, TestClient] = {}

    def client(self, name: str | None = None) -> TestClient:
        if name is None:
            return TestClient(self.app)
        if name not in self._clients:
            client = TestClient(self.app)
            response = client.post(
                f"{API}/auth/login", json={"login": f"{name}@example.test", "password": PASSWORD}
            )
            assert response.status_code == 200, response.text
            self._clients[name] = client
        return self._clients[name]

    def draft(self, *, exercise: str = EXERCISE, reference_id: str | None = None, **overrides: Any):
        body = {
            "exercise_id": exercise,
            "name": "Synthetic reference",
            "provenance": "Generated test geometry",
            "up_vector": UP,
            "sequence": sequence_json(REFERENCE_ANGLES),
            **overrides,
        }
        if reference_id:
            body["reference_id"] = reference_id
        return self.client("supervisor").post(f"{API}/references", json=body)

    def reference(self, *, exercise: str = EXERCISE, reference_id: str | None = None, **overrides: Any):
        """Create and approve a revision. Returns ``(reference_id, revision)``."""
        created = self.draft(exercise=exercise, reference_id=reference_id, **overrides)
        assert created.status_code == 201, created.text
        data = created.json()["data"]
        path = f"{API}/references/{data['reference_id']}/revisions/{data['revision']}/approve"
        approved = self.client("supervisor").post(path)
        assert approved.status_code == 200, approved.text
        return data["reference_id"], data["revision"]

    def session(self, reference: tuple[str, int] | None = None, *, key: str = "create-1") -> str:
        reference_id, revision = reference or self.reference()
        response = self.client("trainee").post(
            f"{API}/sessions",
            json={
                "reference_id": reference_id,
                "reference_revision": revision,
                "exercise_id": EXERCISE,
                "idempotency_key": key,
            },
        )
        assert response.status_code == 201, response.text
        return response.json()["data"]["session_id"]

    def analyse(
        self,
        session_id: str,
        angles: list[float] = PAUSED_ANGLES,
        *,
        invalid: set[int] | None = None,
        name: str = "trainee",
        key: str = "analyse-1",
        sequence: dict[str, Any] | None = None,
        **overrides: Any,
    ):
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,)).fetchone()
        body = {
            "reference_id": row["reference_id"],
            "reference_revision": row["reference_revision"],
            "exercise_id": row["exercise_id"],
            "attempt": sequence or sequence_json(angles, invalid=invalid),
            "idempotency_key": key,
            **overrides,
        }
        return self.client(name).post(f"{API}/sessions/{session_id}/analyse", json=body)

    def count(self, table: str) -> int:
        with self.db.connection() as conn:
            return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
