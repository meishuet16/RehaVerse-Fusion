"""Envelope, error, request-id, CORS and privacy conventions shared by every endpoint."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_unknown_route_returns_structured_404(client: TestClient) -> None:
    response = client.get("/api/v1/not-a-registered-route")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert body["request_id"] == response.headers["x-request-id"]


def test_valid_incoming_request_id_is_echoed(client: TestClient) -> None:
    response = client.get("/api/v1/health", headers={"X-Request-ID": "abc12345-test"})
    assert response.headers["x-request-id"] == "abc12345-test"


def test_invalid_incoming_request_id_is_replaced(client: TestClient) -> None:
    response = client.get("/api/v1/health", headers={"X-Request-ID": "<script>"})
    assert response.headers["x-request-id"] != "<script>"


def test_unexpected_errors_hide_internal_details(settings: Settings) -> None:
    app = create_app(settings)
    boom = APIRouter()

    @boom.get("/api/v1/_boom")
    def _raise() -> None:
        raise RuntimeError("secret internal detail")

    app.include_router(boom)
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/api/v1/_boom")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "secret" not in response.text
    assert response.headers.get("x-request-id")


def test_validation_errors_do_not_echo_input(settings: Settings) -> None:
    app = create_app(settings)
    router = APIRouter()

    @router.get("/api/v1/_typed")
    def _typed(count: int) -> dict[str, int]:
        return {"count": count}

    app.include_router(router)
    with TestClient(app) as client:
        response = client.get("/api/v1/_typed", params={"count": "private-value"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_DATA"
    assert "private-value" not in response.text


def test_cors_allows_local_frontend_only(client: TestClient) -> None:
    allowed = client.get("/api/v1/health", headers={"Origin": "http://localhost:5173"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    denied = client.get("/api/v1/health", headers={"Origin": "https://example.com"})
    assert "access-control-allow-origin" not in denied.headers


def test_privacy_defaults(settings: Settings) -> None:
    assert settings.raw_video_storage_enabled is False
    assert settings.retention_days <= 30
    assert settings.feature_watch_import is False
    assert settings.feature_live_classifier is False


def test_no_route_accepts_raw_video(client: TestClient) -> None:
    paths = client.get("/api/v1/openapi.json").json()["paths"]
    assert paths, "expected the development OpenAPI document"
    assert not any("video" in path.lower() for path in paths)
