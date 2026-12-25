"""Repeated wrong passwords are slowed down; a correct sign-in is never blocked by other logins."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.auth.seed import DEMO_ACCOUNTS, seed
from app.auth.throttle import ADDRESS_FACTOR, LoginThrottle
from app.core.config import Settings
from app.main import create_app

PASSWORD = "synthetic-test-password"
TRAINEE = DEMO_ACCOUNTS[0][0]
SUPERVISOR = DEMO_ACCOUNTS[1][0]


class Clock:
    def __init__(self) -> None:
        self.now = 1_000.0

    def __call__(self) -> float:
        return self.now


def test_allows_attempts_until_the_limit_then_reports_a_wait() -> None:
    clock = Clock()
    throttle = LoginThrottle(3, 60, clock)
    for _ in range(3):
        assert throttle.retry_after("a", "x") == 0
        throttle.record_failure("a", "x")
    assert 0 < throttle.retry_after("a", "x") <= 61


def test_the_lock_ends_after_the_period() -> None:
    clock = Clock()
    throttle = LoginThrottle(2, 60, clock)
    throttle.record_failure("a", "x")
    throttle.record_failure("a", "x")
    clock.now += 59
    assert throttle.retry_after("a", "x") > 0
    clock.now += 2
    assert throttle.retry_after("a", "x") == 0


def test_another_address_or_login_is_not_locked() -> None:
    throttle = LoginThrottle(2, 60, Clock())
    throttle.record_failure("a", "x")
    throttle.record_failure("a", "x")
    assert throttle.retry_after("b", "x") == 0
    assert throttle.retry_after("a", "y") == 0


def test_login_name_is_normalised_so_case_cannot_dodge_the_limit() -> None:
    throttle = LoginThrottle(1, 60, Clock())
    throttle.record_failure("a", "Demo@Example.test")
    assert throttle.retry_after("a", " demo@example.test ") > 0


def test_one_address_trying_many_logins_is_limited_overall() -> None:
    throttle = LoginThrottle(1, 60, Clock())
    for index in range(ADDRESS_FACTOR):
        throttle.record_failure("a", f"user{index}")
    assert throttle.retry_after("a", "brand-new-login") > 0


def test_success_clears_that_login_only() -> None:
    throttle = LoginThrottle(2, 60, Clock())
    throttle.record_failure("a", "x")
    throttle.record_success("a", "x")
    throttle.record_failure("a", "x")
    assert throttle.retry_after("a", "x") == 0


@pytest.fixture
def api(settings: Settings) -> Iterator[TestClient]:
    seed(settings, PASSWORD)
    with TestClient(create_app(settings)) as client:
        yield client


def attempt(client: TestClient, login: str, password: str):
    return client.post("/api/v1/auth/login", json={"login": login, "password": password})


def test_login_is_locked_with_429_and_retry_after(api: TestClient, settings: Settings) -> None:
    for _ in range(settings.login_max_failures):
        assert attempt(api, TRAINEE, "wrong-password").status_code == 401
    locked = attempt(api, TRAINEE, "wrong-password")
    assert locked.status_code == 429
    assert locked.json()["error"]["code"] == "TOO_MANY_REQUESTS"
    assert int(locked.headers["Retry-After"]) > 0
    assert locked.headers["Cache-Control"] == "no-store"
    # Even the right password waits: otherwise the limit could be probed for the answer.
    assert attempt(api, TRAINEE, PASSWORD).status_code == 429
    assert "set-cookie" not in attempt(api, TRAINEE, PASSWORD).headers


def test_another_account_still_signs_in_while_one_is_locked(api: TestClient, settings: Settings) -> None:
    for _ in range(settings.login_max_failures):
        attempt(api, TRAINEE, "wrong-password")
    assert attempt(api, SUPERVISOR, PASSWORD).status_code == 200


def test_a_correct_sign_in_resets_the_count(api: TestClient, settings: Settings) -> None:
    for _ in range(settings.login_max_failures - 1):
        attempt(api, TRAINEE, "wrong-password")
    assert attempt(api, TRAINEE, PASSWORD).status_code == 200
    for _ in range(settings.login_max_failures - 1):
        assert attempt(api, TRAINEE, "wrong-password").status_code == 401
