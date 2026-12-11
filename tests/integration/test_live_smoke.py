"""Live HTTP smoke test against running servers.

Skipped unless REHAVERSE_SMOKE=1. Start the backend (and optionally the frontend)
first, then run::

    REHAVERSE_SMOKE=1 backend/.venv/Scripts/python -m pytest tests/integration

``REHAVERSE_BACKEND_URL`` (default http://localhost:8000) and
``REHAVERSE_FRONTEND_URL`` (default http://localhost:5173) select the targets.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

import pytest

pytestmark = pytest.mark.skipif(os.environ.get("REHAVERSE_SMOKE") != "1", reason="set REHAVERSE_SMOKE=1")

BACKEND = os.environ.get("REHAVERSE_BACKEND_URL", "http://localhost:8000")
FRONTEND = os.environ.get("REHAVERSE_FRONTEND_URL", "http://localhost:5173")


def _get(url: str) -> tuple[int, dict]:
    try:
        with urllib.request.urlopen(url, timeout=5) as response:  # local URLs only
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def test_backend_health_and_readiness() -> None:
    assert _get(f"{BACKEND}/api/v1/health")[0] == 200
    status, body = _get(f"{BACKEND}/api/v1/health/ready")
    assert status == 200, body


def test_frontend_proxy_reaches_backend() -> None:
    try:
        status, body = _get(f"{FRONTEND}/api/v1/exercises")
    except urllib.error.URLError:
        pytest.skip("frontend dev server is not running")
    assert status == 200
    assert {item["exercise_id"] for item in body["data"]} == {"FORWARD_ARM_RAISE", "SHOULDER_ABDUCTION"}
