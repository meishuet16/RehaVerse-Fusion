"""Local accounts, cookie sessions and origin checks."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.auth.seed import DEMO_ACCOUNTS, seed
from app.core.config import Settings
from app.db.connection import Database
from app.main import create_app

PASSWORD = "synthetic-test-password"
TRAINEE = DEMO_ACCOUNTS[0][0]


@pytest.fixture
def api(settings: Settings) -> Iterator[TestClient]:
    seed(settings, PASSWORD)
    with TestClient(create_app(settings)) as client:
        yield client


def sign_in(client: TestClient, login: str = TRAINEE, password: str = PASSWORD):
    return client.post("/api/v1/auth/login", json={"login": login, "password": password})


def test_me_requires_identity(api: TestClient) -> None:
    response = api.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


@pytest.mark.parametrize(("login", "role", "pseudonym"), DEMO_ACCOUNTS)
def test_each_demo_account_signs_in(api: TestClient, login: str, role: str, pseudonym: str) -> None:
    assert sign_in(api, login).status_code == 200
    assert api.get("/api/v1/auth/me").json()["data"] == {"pseudonym": pseudonym, "role": role}


def test_cookie_is_http_only_and_same_site_strict(api: TestClient) -> None:
    cookie = sign_in(api).headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "max-age=7200" in cookie


@pytest.mark.parametrize(("login", "password"), [(TRAINEE, "wrong-password"), ("nobody@example.test", "x")])
def test_wrong_password_and_unknown_login_look_identical(api: TestClient, login: str, password: str) -> None:
    response = sign_in(api, login, password)
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Incorrect login or password."
    assert "set-cookie" not in response.headers


def test_logout_revokes_the_server_side_session(api: TestClient) -> None:
    sign_in(api)
    token = api.cookies["rehaverse_session"]
    assert api.post("/api/v1/auth/logout").status_code == 200
    api.cookies.clear()
    api.cookies.set("rehaverse_session", token)
    assert api.get("/api/v1/auth/me").status_code == 401


def test_expiry_is_enforced_by_the_server(api: TestClient, database: Database) -> None:
    sign_in(api)
    with database.transaction() as conn:
        conn.execute("UPDATE auth_sessions SET expires_at = 1")
    assert api.get("/api/v1/auth/me").status_code == 401


def test_only_hashes_are_stored(api: TestClient, database: Database) -> None:
    sign_in(api)
    token = api.cookies["rehaverse_session"]
    with database.connection() as conn:
        dump = "\n".join(conn.iterdump())
    assert token not in dump and PASSWORD not in dump


def test_untrusted_origin_is_rejected(api: TestClient) -> None:
    response = api.post(
        "/api/v1/auth/login",
        json={"login": TRAINEE, "password": PASSWORD},
        headers={"Origin": "https://evil.example"},
    )
    assert response.status_code == 403


def test_local_frontend_origin_is_allowed(api: TestClient) -> None:
    response = api.post(
        "/api/v1/auth/login",
        json={"login": TRAINEE, "password": PASSWORD},
        headers={"Origin": "http://localhost:5173"},
    )
    assert response.status_code == 200


def test_login_rejects_a_client_supplied_role(api: TestClient) -> None:
    response = api.post(
        "/api/v1/auth/login", json={"login": TRAINEE, "password": PASSWORD, "role": "SUPERVISOR"}
    )
    assert response.status_code == 422


def test_seeding_is_refused_in_production(settings: Settings) -> None:
    with pytest.raises(ValueError, match="production"):
        seed(settings.model_copy(update={"environment": "production"}), PASSWORD)
