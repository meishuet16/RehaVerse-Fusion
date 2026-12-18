"""Benchmark API security: path safety, bounded reads, no ML imports, no leaks, integration status."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from benchmark_fixtures import standard_evidence, uiprmd_manifest, write_index, write_run
from fastapi.testclient import TestClient
from test_benchmark_api import isolated_app

from app.api.deps import get_current_actor
from app.auth.service import Actor
from app.benchmark.repository import MAX_FILE_BYTES, MAX_RUNS, BenchmarkRepository, EvidenceUnavailableError
from app.core.config import Settings
from app.main import create_app

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _link_dir(link: Path, target: Path) -> None:
    """Directory link: symlink if permitted, else a Windows junction; skip if neither works."""
    try:
        link.symlink_to(target, target_is_directory=True)
        return
    except OSError:
        pass
    if sys.platform == "win32":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
        return
    pytest.skip("cannot create directory links here")


@pytest.mark.parametrize(
    "run_id",
    [
        "..%2F..%2Fbackend%2F.env.example",
        "%2e%2e/%2e%2e/etc/passwd",
        "uiprmd_test_run/../p2/permissions.json",
        "C:%5CWindows%5Cwin.ini",
        "p2/permissions.json",
        "uiprmd_test_run__logreg/manifest.json",
    ],
)
def test_traversal_and_file_ids_are_404(tmp_path: Path, run_id: str) -> None:
    standard_evidence(tmp_path)
    with TestClient(isolated_app(tmp_path)) as client:
        response = client.get(f"/api/v1/benchmark/runs/{run_id}")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
    assert "GRANTED" not in response.text and "records" not in response.text


@pytest.mark.parametrize("folder", ["../outside", "..", "/abs/path", "C:\\abs", "p2", "a/b", ".hidden"])
def test_unsafe_index_entries_are_rejected(tmp_path: Path, folder: str) -> None:
    root = tmp_path / "evidence"
    write_index(root, [folder])
    assert BenchmarkRepository(root).list_runs() == []


def test_linked_run_folder_outside_root_is_refused(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    folder = write_run(outside, uiprmd_manifest())
    root = tmp_path / "evidence"
    write_index(root, [folder])
    _link_dir(root / folder, outside / folder)
    assert BenchmarkRepository(root).list_runs() == []


def test_linked_evidence_root_is_unavailable(tmp_path: Path) -> None:
    real = tmp_path / "real"
    standard_evidence(real)
    link = tmp_path / "link"
    _link_dir(link, real)
    with pytest.raises(EvidenceUnavailableError):
        BenchmarkRepository(link).list_runs()


def test_oversized_files_and_index_are_bounded(tmp_path: Path) -> None:
    folder = write_run(tmp_path, uiprmd_manifest())
    (tmp_path / folder / "evidence.json").write_text(json.dumps({"pad": "x" * (MAX_FILE_BYTES + 1)}))
    write_index(tmp_path, [folder])
    assert BenchmarkRepository(tmp_path).list_runs() == []
    write_index(tmp_path, [f"run{i}" for i in range(MAX_RUNS + 1)])
    with pytest.raises(EvidenceUnavailableError):
        BenchmarkRepository(tmp_path).list_runs()


def test_responses_expose_no_paths_or_unmapped_evidence(tmp_path: Path) -> None:
    root = tmp_path / "evidence"
    folders = standard_evidence(root)
    evidence_path = root / folders[0] / "evidence.json"
    evidence = json.loads(evidence_path.read_text())
    evidence["findings"] = ["uiprmd-abcdef123456 TEST-ONLY pseudonymous key"]
    evidence_path.write_text(json.dumps(evidence))
    with TestClient(isolated_app(root)) as client:
        text = client.get("/api/v1/benchmark/runs").text
    assert str(tmp_path) not in text and str(root).replace("\\", "\\\\") not in text
    assert "uiprmd-abcdef123456" not in text and "permission_id" not in text


def test_benchmark_package_imports_no_ml_or_session_code() -> None:
    code = (
        "import sys, app.benchmark.router, app.benchmark.repository, app.benchmark.mapping\n"
        "bad = [m for m in sys.modules if m.split('.')[0] in "
        "{'numpy','pandas','scipy','sklearn','torch','ml','evaluation','matplotlib'}"
        " or m.startswith(('app.sessions','app.db'))]\n"
        "print(','.join(sorted(bad)))"
    )
    env = {**os.environ, "PYTHONPATH": str(BACKEND_DIR)}
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=BACKEND_DIR, env=env, capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == ""


def test_central_app_serves_benchmark_to_evaluators_only(settings: Settings) -> None:
    """The central router registers benchmark evidence for evaluators; everyone else is refused."""
    url = "/api/v1/benchmark/runs"
    app = create_app(settings)
    with TestClient(app) as client:
        assert client.get(url).status_code == 401
        for role in ("TRAINEE", "SUPERVISOR"):
            app.dependency_overrides[get_current_actor] = lambda role=role: Actor("a", role, "p")
            response = client.get(url)
            assert response.status_code == 403
            assert response.json()["error"]["code"] == "FORBIDDEN"
        app.dependency_overrides[get_current_actor] = lambda: Actor("a", "EVALUATOR", "p")
        assert client.get(url).status_code in (200, 503)
        assert client.get("/api/v1/health/ready").status_code == 200


def test_duplicate_permissions_are_unavailable(tmp_path):
    grant = {"permission_id": "duplicate", "dataset": "UIPRMD", "status": "GRANTED"}
    write_index(tmp_path, [], [grant, grant])
    with pytest.raises(EvidenceUnavailableError):
        BenchmarkRepository(tmp_path).list_runs()


def test_bound_matrix_version_and_privacy(tmp_path):
    m = uiprmd_manifest()
    m["metrics"].update(confusion_00=10, confusion_01=10, confusion_10=10, confusion_11=10)
    folder = write_run(tmp_path, m)
    write_index(tmp_path, [folder])
    repo = BenchmarkRepository(tmp_path)
    assert repo.list_runs()[0].metrics["confusion_11"] == 10
    path = tmp_path / folder / "manifest.json"
    m["seed"] = 13
    path.write_text(json.dumps(m))
    assert repo.list_runs() == []
    write_run(tmp_path, {**m, "limitations": ["participant: private"]})
    assert repo.list_runs() == []
    m["metrics"]["confusion_00"] = 2
    write_run(tmp_path, m)
    assert repo.list_runs() == []


def test_inconsistent_population_is_never_compared(tmp_path):
    from benchmark_fixtures import evidence_for

    second = uiprmd_manifest("another/cnn1d")
    folders = [
        write_run(tmp_path, uiprmd_manifest()),
        write_run(tmp_path, second, evidence_for(second, split_hash="c" * 64)),
    ]
    write_index(tmp_path, folders)
    with pytest.raises(EvidenceUnavailableError):
        BenchmarkRepository(tmp_path).list_runs()
