"""Synthetic HTTP checks using the application factory and an isolated test mount.

This does not establish registration by the central application router.
"""

from pathlib import Path

from benchmark_fixtures import standard_evidence, write_index
from fastapi.testclient import TestClient

from app.api.router import API_PREFIX
from app.benchmark import router as benchmark
from app.benchmark.repository import BenchmarkRepository
from app.contracts.models import BenchmarkRun
from app.core.config import Settings
from app.main import create_app


def test_persistent_allowlist_and_recovery(settings: Settings, tmp_path: Path) -> None:
    root = tmp_path / "synthetic"
    url = API_PREFIX + "/benchmark/runs"

    def mounted_client() -> TestClient:
        app = create_app(settings)
        app.include_router(benchmark.router, prefix=API_PREFIX)
        app.dependency_overrides[benchmark.get_benchmark_repository] = lambda: BenchmarkRepository(root)
        return TestClient(app)

    with mounted_client() as client:
        assert client.get(url).status_code == 503
        write_index(root, [])
        assert client.get(url).json()["data"] == []
        standard_evidence(root)
        data = client.get(url).json()["data"]
        assert len(data) == 2
        for raw in data:
            run = BenchmarkRun.model_validate(raw)
            response = client.get(f"{url}/{run.run_id}")
            assert response.status_code == 200
            assert response.json()["data"] == raw
            assert response.json()["request_id"] == response.headers["x-request-id"]
            assert str(root) not in response.text
            assert client.delete(f"{url}/{run.run_id}").status_code == 405

    with mounted_client() as client:
        assert client.get(url).json()["data"] == data
        write_index(root, [])
        assert client.get(url).json()["data"] == []
        assert client.get(f"{url}/{data[0]['run_id']}").status_code == 404
        (root / "p2" / "permissions.json").write_text("invalid")
        assert client.get(url).status_code == 503
        assert client.get(API_PREFIX + "/health/ready").status_code == 200
