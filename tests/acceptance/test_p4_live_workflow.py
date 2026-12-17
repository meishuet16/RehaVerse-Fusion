"""Opt-in tests against real local services and explicitly disposable test sessions.

No credentials, responses or movement data are written to evidence. See README.md.
"""

import hashlib
import json
import os
from pathlib import Path
from time import perf_counter
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import uuid4

import pytest
from pydantic import ValidationError

from contracts.shared.v1.models import (
    DeletionResponse,
    HistoryResponse,
    ReplayResponse,
    ReviewRequest,
    ReviewResponse,
    SessionResponse,
)

pytestmark = pytest.mark.skipif(
    os.environ.get("P4_ACCEPTANCE_LIVE") != "1", reason="BLOCKED: real P4 acceptance services not enabled"
)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def setting(name):
    value = os.environ.get("P4_" + name)
    if not value:
        pytest.skip("BLOCKED: P4_" + name + " is required")
    return value


def request(method, path, actor, body=None):
    base = os.environ.get("P4_API_BASE", "http://127.0.0.1:8000/api/v1").rstrip("/")
    url = urlsplit(base)
    if url.scheme not in ("http", "https") or url.hostname not in ("localhost", "127.0.0.1", "::1"):
        pytest.fail("P4_API_BASE must identify a local test service")
    headers = {"Accept": "application/json"}
    # Supply the actual service's existing authentication, without logging it.
    authorization = os.environ.get("P4_" + actor + "_AUTHORIZATION")
    cookie = os.environ.get("P4_" + actor + "_COOKIE")
    if not authorization and not cookie:
        pytest.skip("BLOCKED: real credentials for " + actor + " are required")
    if authorization:
        headers["Authorization"] = authorization
    if cookie:
        headers["Cookie"] = cookie
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    req = Request(base + path, data=data, headers=headers, method=method)
    try:
        with build_opener(NoRedirect).open(req, timeout=15) as response:
            status, raw = response.status, response.read()
    except HTTPError as error:
        status, raw = error.code, error.read()
    except (URLError, TimeoutError):
        pytest.fail("Real local service is unreachable", pytrace=False)
    try:
        payload = json.loads(raw)
    except (ValueError, UnicodeError):
        pytest.fail("Service returned invalid JSON", pytrace=False)
    return status, payload


def validated(model, payload):
    try:
        return model.model_validate(payload).data
    except ValidationError:
        pytest.fail("Response does not match " + model.__name__, pytrace=False)


def success(method, path, actor, model, body=None):
    status, payload = request(method, path, actor, body)
    if status != 200:
        pytest.fail(f"Expected {model.__name__}, received HTTP {status}", pytrace=False)
    return validated(model, payload)


def session_path(session_id):
    return "/sessions/" + quote(session_id, safe="")


def disposable_review_path():
    session_id = setting("REVIEW_SESSION_ID")
    check(
        session_id not in (os.environ.get("P4_SESSION_ID"), os.environ.get("P4_DELETE_SESSION_ID")),
        "Review writes require a separate disposable session",
    )
    return session_path(session_id)


def check(condition, message):
    # Avoid pytest assertion introspection of protected response objects.
    if not condition:
        pytest.fail(message, pytrace=False)


def test_authorized_replay_and_history():
    session_id = setting("SESSION_ID")
    path = session_path(session_id)
    session = success("GET", path, "SUPERVISOR", SessionResponse)
    check(session.status == "SAVED" and session.binding.session_id == session_id, "Session binding mismatch")
    replay = success("GET", path + "/replay", "SUPERVISOR", ReplayResponse)
    history = success("GET", path + "/reviews", "SUPERVISOR", HistoryResponse)
    check(replay.binding == history.binding == session.binding, "Replay or history binding mismatch")
    check(history.original_statements == replay.statements, "Original feedback changed")
    check(history.revision == len(history.events), "History revision mismatch")


@pytest.mark.parametrize("actor", ["UNASSIGNED", "OTHER_OWNER"])
def test_unassigned_cannot_read_replay_or_reviews(actor):
    path = session_path(setting("SESSION_ID"))
    for suffix in ("", "/replay", "/reviews"):
        status, _ = request("GET", path + suffix, actor)
        check(status in (401, 403, 404), "Unauthorized read was not denied")


def test_review_round_trip_idempotency_and_conflict():
    if os.environ.get("P4_ALLOW_REVIEW_WRITE") != "1":
        pytest.skip("BLOCKED: disposable review writes not enabled")
    path = disposable_review_path()
    history = success("GET", path + "/reviews", "SUPERVISOR", HistoryResponse)
    replay = success("GET", path + "/replay", "SUPERVISOR", ReplayResponse)
    check(history.binding == replay.binding, "Replay binding mismatch")
    original = history.original_statements
    if not original:
        pytest.fail("Disposable session must have an original feedback statement", pytrace=False)
    statement_id = original[0].statement_id
    latest = next((e.event_id for e in reversed(history.events) if e.statement_id == statement_id), None)
    revision = history.revision
    for action in ("NOTE", "CORRECT", "DISMISS"):
        body = dict(
            action=action,
            statement_id=None if action == "NOTE" else statement_id,
            text="" if action == "DISMISS" else "Acceptance test " + action,
            reason="" if action == "NOTE" else "Disposable acceptance check",
            analysis_id=history.binding.analysis_id,
            reference_revision=history.binding.reference_revision,
            expected_revision=revision,
            idempotency_key=str(uuid4()),
            supersedes_id=None if action == "NOTE" else latest,
        )
        ReviewRequest.model_validate(body)
        receipt = success("POST", path + "/reviews", "SUPERVISOR", ReviewResponse, body)
        retry = success("POST", path + "/reviews", "SUPERVISOR", ReviewResponse, body)
        check(
            receipt == retry and receipt.binding == history.binding and receipt.revision == revision + 1,
            "Review receipt or idempotent retry mismatch",
        )
        stale = dict(body, idempotency_key=str(uuid4()))
        status, _ = request("POST", path + "/reviews", "SUPERVISOR", stale)
        check(status == 409, "Stale review revision did not conflict")
        revision += 1
        if action != "NOTE":
            latest = receipt.event_id
    refreshed = success("GET", path + "/reviews", "SUPERVISOR", HistoryResponse)
    check(
        refreshed.revision == revision and refreshed.original_statements == original, "Review history changed"
    )
    check(
        [e.action for e in refreshed.events[-3:]] == ["NOTE", "CORRECT", "DISMISS"], "Review actions missing"
    )


def test_trainee_and_unassigned_cannot_write():
    if os.environ.get("P4_ALLOW_REVIEW_WRITE") != "1":
        pytest.skip("BLOCKED: disposable review writes not enabled")
    path = disposable_review_path()
    history = success("GET", path + "/reviews", "SUPERVISOR", HistoryResponse)
    body = dict(
        action="NOTE",
        statement_id=None,
        text="Acceptance denial check",
        reason="",
        analysis_id=history.binding.analysis_id,
        reference_revision=history.binding.reference_revision,
        expected_revision=history.revision,
        idempotency_key=str(uuid4()),
        supersedes_id=None,
    )
    for actor in ("TRAINEE", "UNASSIGNED"):
        status, _ = request("POST", path + "/reviews", actor, dict(body, idempotency_key=str(uuid4())))
        check(status in (401, 403, 404), "Unauthorized write was not denied")
    refreshed = success("GET", path + "/reviews", "SUPERVISOR", HistoryResponse)
    check(refreshed.revision == history.revision, "Unauthorized write changed history")


def test_forged_actor_and_unknown_statement_rejected():
    if os.environ.get("P4_ALLOW_REVIEW_WRITE") != "1":
        pytest.skip("BLOCKED: disposable review writes not enabled")
    path = disposable_review_path()
    history = success("GET", path + "/reviews", "SUPERVISOR", HistoryResponse)
    body = dict(
        action="NOTE",
        statement_id=None,
        text="Acceptance validation check",
        reason="",
        analysis_id=history.binding.analysis_id,
        reference_revision=history.binding.reference_revision,
        expected_revision=history.revision,
        idempotency_key=str(uuid4()),
        supersedes_id=None,
    )
    status, _ = request("POST", path + "/reviews", "SUPERVISOR", dict(body, actor_id="forged"))
    check(status == 422, "Forged actor field was not rejected")
    invalid = dict(
        body,
        action="CORRECT",
        statement_id="unknown-acceptance-statement",
        reason="Validation check",
        idempotency_key=str(uuid4()),
    )
    status, _ = request("POST", path + "/reviews", "SUPERVISOR", invalid)
    check(status == 422, "Unknown statement was not rejected")
    refreshed = success("GET", path + "/reviews", "SUPERVISOR", HistoryResponse)
    check(refreshed.revision == history.revision, "Invalid request changed history")


def test_statement_from_another_session_is_rejected():
    if os.environ.get("P4_ALLOW_REVIEW_WRITE") != "1":
        pytest.skip("BLOCKED: disposable review writes not enabled")
    target = setting("REVIEW_SESSION_ID")
    other = setting("OTHER_REVIEW_SESSION_ID")
    check(
        other not in (target, os.environ.get("P4_SESSION_ID"), os.environ.get("P4_DELETE_SESSION_ID")),
        "Cross-session test requires two distinct disposable sessions",
    )
    path = disposable_review_path()
    history = success("GET", path + "/reviews", "SUPERVISOR", HistoryResponse)
    other_history = success("GET", session_path(other) + "/reviews", "SUPERVISOR", HistoryResponse)
    local_ids = {s.statement_id for s in history.original_statements}
    foreign = next(
        (s.statement_id for s in other_history.original_statements if s.statement_id not in local_ids), None
    )
    if foreign is None:
        pytest.skip("BLOCKED: distinct statement IDs are required in the second disposable session")
    body = dict(
        action="CORRECT",
        statement_id=foreign,
        text="Acceptance check",
        reason="Validation check",
        analysis_id=history.binding.analysis_id,
        reference_revision=history.binding.reference_revision,
        expected_revision=history.revision,
        idempotency_key=str(uuid4()),
        supersedes_id=None,
    )
    status, _ = request("POST", path + "/reviews", "SUPERVISOR", body)
    check(status == 422, "Cross-session statement was not rejected")
    refreshed = success("GET", path + "/reviews", "SUPERVISOR", HistoryResponse)
    check(refreshed.revision == history.revision, "Cross-session request changed history")


def test_delete_disposable_session_and_conceal_linked_resources():
    if os.environ.get("P4_ALLOW_DELETE") != "1":
        pytest.skip("BLOCKED: disposable deletion not enabled")
    session_id = setting("DELETE_SESSION_ID")
    if session_id in (os.environ.get("P4_SESSION_ID"), os.environ.get("P4_REVIEW_SESSION_ID")):
        pytest.fail("Deletion requires a separate disposable session", pytrace=False)
    path = session_path(session_id)
    session = success("GET", path, "OWNER", SessionResponse)
    check(session.binding.session_id == session_id, "Deletion session binding mismatch")
    receipt = success("DELETE", path, "OWNER", DeletionResponse)
    check(receipt.session_id == session_id and receipt.deleted, "Deletion receipt mismatch")
    for suffix in ("", "/replay", "/reviews"):
        status, _ = request("GET", path + suffix, "OWNER")
        check(status == 404, "Deleted resource remains accessible or returned an unexpected status")


def test_measure_authorized_replay_read_on_target_device():
    if os.environ.get("P4_MEASURE_REPLAY") != "1" or os.environ.get("P4_TARGET_DEVICE_CONFIRMED") != "1":
        pytest.skip("BLOCKED: target device and measurement must be explicitly confirmed")
    path = session_path(setting("SESSION_ID")) + "/replay"
    timings = []
    for _ in range(10):
        start = perf_counter()
        success("GET", path, "SUPERVISOR", ReplayResponse)
        timings.append(round((perf_counter() - start) * 1000, 3))
    # This measures the HTTP read plus validation, excluding browser rendering.
    print(json.dumps({"metric": "authorized_replay_read_and_validation_ms", "samples": timings}))


def test_persistence_checkpoint():
    mode = os.environ.get("P4_CHECKPOINT_MODE")
    if mode not in ("record", "verify"):
        pytest.skip("BLOCKED: persistence checkpoint mode must be record or verify")
    checkpoint = Path(setting("CHECKPOINT_FILE")).resolve()
    root = Path(__file__).resolve().parents[2]
    check(not checkpoint.is_relative_to(root), "Checkpoint must be outside the repository")
    path = session_path(setting("SESSION_ID"))
    replay = success("GET", path + "/replay", "SUPERVISOR", ReplayResponse)
    history = success("GET", path + "/reviews", "SUPERVISOR", HistoryResponse)
    check(replay.binding == history.binding, "Checkpoint binding mismatch")

    def digest(value):
        encoded = json.dumps(value.model_dump(mode="json"), sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(encoded).hexdigest()

    actual = {
        "replay_sha256": digest(replay),
        "history_sha256": digest(history),
        "revision": history.revision,
    }
    if mode == "record":
        try:
            with checkpoint.open("x", encoding="utf-8") as output:
                json.dump(actual, output)
        except OSError:
            pytest.fail("Checkpoint could not be created without overwriting", pytrace=False)
    else:
        try:
            expected = json.loads(checkpoint.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pytest.fail("Checkpoint could not be read", pytrace=False)
        check(actual == expected, "Replay or review changed since the recorded checkpoint")
