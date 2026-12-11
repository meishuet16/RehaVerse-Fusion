from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_health_reports_ok(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["data"]["status"] == "ok"
    assert body["request_id"] == response.headers["x-request-id"]


def test_ready_checks_database_and_migrations(client: TestClient) -> None:
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json()["data"] == {
        "status": "ready",
        "checks": {"database": "ok", "foreign_keys": "ok", "migrations": "ok"},
    }


def test_ready_fails_when_migrations_pending(tmp_path: Path) -> None:
    settings = Settings(environment="test", database_path=tmp_path / "db.sqlite", auto_migrate=False)
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/health/ready")
    assert response.status_code == 503
    error = response.json()["error"]
    assert error["code"] == "SERVICE_NOT_READY"
    assert error["details"]["migrations"] == "pending"


def test_ready_fails_when_database_unusable(tmp_path: Path) -> None:
    # A directory where the database file should be makes SQLite unable to open it.
    bad_path = tmp_path / "not-a-file"
    bad_path.mkdir()
    settings = Settings(environment="test", database_path=bad_path, auto_migrate=False)
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/health/ready")
    assert response.status_code == 503
    assert response.json()["error"]["details"]["database"] == "unavailable"


def test_ready_does_not_require_optional_hardware_or_models(client: TestClient) -> None:
    checks = client.get("/api/v1/health/ready").json()["data"]["checks"]
    assert set(checks) == {"database", "foreign_keys", "migrations"}
