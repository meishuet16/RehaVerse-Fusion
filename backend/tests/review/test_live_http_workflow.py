"""TCP HTTP and process-restart integration using only synthetic test identities."""

import json
import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPCookieProcessor, Request, build_opener

from tests.p1_support import API, PASSWORD, REFERENCE_ANGLES, World, sequence_json


def client(base):
    opener = build_opener(HTTPCookieProcessor(CookieJar()))

    def call(method, path, body=None):
        req = Request(
            base + API + path,
            method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type": "application/json"},
        )
        try:
            response = opener.open(req, timeout=15)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    return call


@contextmanager
def server(db_path: Path, attestation: Path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = {**os.environ, "P4_TEST_DB": str(db_path), "P4_TEST_ATTESTATION": str(attestation)}
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "tests.p4_live_app:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "error",
        ],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(200):
            if process.poll() is not None:
                raise RuntimeError("Test server exited before startup")
            try:
                client(base)("GET", "/health")
                break
            except (URLError, OSError):
                time.sleep(0.1)
        else:
            raise RuntimeError("Test server did not start")
        yield base
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)


def test_tcp_workflow_restart_and_delete(settings, tmp_path):
    # Only accounts are seeded locally. The workflow itself uses the TCP server.
    World(settings)
    attestation = tmp_path / "test-attestation.json"
    with server(settings.database_path, attestation) as base:
        trainee, supervisor, anonymous = client(base), client(base), client(base)
        for request, name in ((trainee, "trainee"), (supervisor, "supervisor")):
            status, _ = request(
                "POST", "/auth/login", {"login": name + "@example.test", "password": PASSWORD}
            )
            assert status == 200
        reference = sequence_json(REFERENCE_ANGLES)
        reference["source"] = "APPROVED_RECORDING"
        status, result = supervisor(
            "POST",
            "/references",
            {
                "exercise_id": "FORWARD_ARM_RAISE",
                "name": "Test reference",
                "provenance": "Synthetic test only",
                "up_vector": [0, -1, 0],
                "capture_fps": 30,
                "sequence": reference,
            },
        )
        assert status == 201, result
        ref = result["data"]
        rid, rev = ref["reference_id"], ref["revision"]
        assert supervisor("POST", f"/references/{rid}/revisions/{rev}/approve")[0] == 200
        status, result = trainee(
            "POST",
            "/sessions",
            {
                "reference_id": rid,
                "reference_revision": rev,
                "exercise_id": "FORWARD_ARM_RAISE",
                "idempotency_key": "tcp-create",
            },
        )
        assert status == 201, result
        sid = result["data"]["session_id"]
        attempt = sequence_json(REFERENCE_ANGLES)
        attempt["source"] = "APPROVED_RECORDING"
        status, result = trainee(
            "POST",
            f"/sessions/{sid}/analyse",
            {
                "reference_id": rid,
                "reference_revision": rev,
                "exercise_id": "FORWARD_ARM_RAISE",
                "attempt": attempt,
                "idempotency_key": "tcp-analyse",
            },
        )
        assert status == 200 and result["data"]["status"] == "ANALYSED", result
        assert trainee("POST", f"/sessions/{sid}/save")[0] == 200
        assert anonymous("GET", f"/sessions/{sid}/replay")[0] == 401
        status, replay = trainee("GET", f"/sessions/{sid}/replay")
        assert status == 200
        aid = replay["data"]["binding"]["analysis_id"]
        # A test-only attestation, bound to this exact synthetic fixture.
        attestation.write_text(json.dumps([[sid, rid, rev, aid]]), encoding="utf-8")
        body = {
            "action": "NOTE",
            "statement_id": None,
            "text": "Test note",
            "reason": "",
            "analysis_id": aid,
            "reference_revision": rev,
            "expected_revision": 0,
            "idempotency_key": "tcp-note",
            "supersedes_id": None,
        }
        status, receipt = supervisor("POST", f"/sessions/{sid}/reviews", body)
        assert status == 200, receipt
    with server(settings.database_path, attestation) as base:
        supervisor, trainee = client(base), client(base)
        for request, name in ((trainee, "trainee"), (supervisor, "supervisor")):
            assert (
                request("POST", "/auth/login", {"login": name + "@example.test", "password": PASSWORD})[0]
                == 200
            )
        status, history = supervisor("GET", f"/sessions/{sid}/reviews")
        assert status == 200 and history["data"]["events"][0] == receipt["data"]
        assert trainee("DELETE", f"/sessions/{sid}")[0] == 200
        assert supervisor("GET", f"/sessions/{sid}/reviews")[0] == 404
        assert supervisor("POST", f"/sessions/{sid}/reviews", body)[0] == 404
