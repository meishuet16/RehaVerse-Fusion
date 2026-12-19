"""Benchmark feature router mounted in an isolated app (not the central router).

The app here reuses the project's conventions (error handlers, request-id
middleware, ``/api/v1`` prefix) but includes only the benchmark router. That
mirrors P1's planned one-line registration without editing ``app/api/router.py``.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from benchmark_fixtures import standard_evidence, write_index
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient

from app.benchmark import router as benchmark
from app.benchmark.repository import BenchmarkRepository
from app.core.errors import register_error_handlers
from app.core.middleware import RequestContextMiddleware


def isolated_app(evidence_root: Path) -> FastAPI:
    app = FastAPI()
    register_error_handlers(app)
    app.add_middleware(RequestContextMiddleware)
    api = APIRouter(prefix="/api/v1")
    api.include_router(benchmark.router)
    app.include_router(api)
    app.dependency_overrides[benchmark.get_benchmark_repository] = lambda: BenchmarkRepository(evidence_root)
    return app


@pytest.fixture
def evidence(tmp_path: Path) -> Path:
    root = tmp_path / "evidence"
    standard_evidence(root)
    return root


@pytest.fixture
def api(evidence: Path) -> Iterator[TestClient]:
    with TestClient(isolated_app(evidence)) as client:
        yield client


def test_list_returns_envelope_and_request_id(api: TestClient) -> None:
    response = api.get("/api/v1/benchmark/runs", headers={"X-Request-ID": "bench-test-01"})
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"data", "request_id"}
    assert body["request_id"] == response.headers["x-request-id"] == "bench-test-01"
    assert [r["run_id"] for r in body["data"]] == ["kimore_test_run/ridge", "uiprmd_test_run/logreg"]


def test_get_by_id_with_slash(api: TestClient) -> None:
    response = api.get("/api/v1/benchmark/runs/uiprmd_test_run/logreg")
    assert response.status_code == 200
    assert response.json()["data"]["metrics"]["macro_f1"] == 0.5


def test_unknown_id_is_structured_404(api: TestClient) -> None:
    response = api.get("/api/v1/benchmark/runs/does_not_exist/ridge")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert body["request_id"] == response.headers["x-request-id"]


def test_empty_collection(tmp_path: Path) -> None:
    write_index(tmp_path, [])
    with TestClient(isolated_app(tmp_path)) as client:
        response = client.get("/api/v1/benchmark/runs")
    assert response.status_code == 200 and response.json()["data"] == []


def test_unavailable_evidence_is_503_without_details(tmp_path: Path) -> None:
    with TestClient(isolated_app(tmp_path / "missing")) as client:
        listing = client.get("/api/v1/benchmark/runs")
        single = client.get("/api/v1/benchmark/runs/uiprmd_test_run/logreg")
    for response in (listing, single):
        assert response.status_code == 503
        assert response.json()["error"] == {
            "code": "BENCHMARK_EVIDENCE_UNAVAILABLE",
            "message": "Published benchmark evidence is currently unavailable.",
        }
        assert "missing" not in response.text


def test_read_only(api: TestClient) -> None:
    for method in ("post", "put", "patch", "delete"):
        response = getattr(api, method)("/api/v1/benchmark/runs")
        assert response.status_code == 405
        assert response.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_grant_changes_apply_without_restart(api: TestClient, evidence: Path) -> None:
    import json

    path = evidence / "p2" / "permissions.json"
    registry = json.loads(path.read_text())
    grant = next(row for row in registry["records"] if row["dataset"] == "UIPRMD")
    url = "/api/v1/benchmark/runs"
    detail = url + "/uiprmd_test_run/logreg"
    grant.update(dataset_fingerprint="a" * 64, split_hash="b" * 64, run_ids=["uiprmd_test_run/logreg"])
    path.write_text(json.dumps(registry))
    for endpoint in (url, detail):
        response = api.get(endpoint)
        assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    for key, invalid in (
        ("split_hash", "c" * 64),
        ("dataset_fingerprint", "d" * 64),
        ("commit", "abcdef0"),
        ("run_ids", []),
        ("status", "REVOKED"),
    ):
        path.write_text(json.dumps({"records": [{**grant, key: invalid}]}))
        assert api.get(detail).status_code == 404
        assert api.get(url).json()["data"] == []


def test_duplicate_registry_keys_fail_closed(api: TestClient, evidence: Path) -> None:
    (evidence / "p2" / "permissions.json").write_text('{"records": [], "records": []}')
    assert api.get("/api/v1/benchmark/runs").status_code == 503
