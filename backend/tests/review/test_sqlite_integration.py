"""Real P1 SQLite and ASGI integration. Provenance is attested only in this test."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.review.sqlite_backend import SqliteReviewBackend, get_review_backend
from tests.p1_support import API, REFERENCE_ANGLES, World, sequence_json
from tests.p4_replay_access import enable_test_replay


@pytest.fixture
def integrated(settings: Settings):
    world = World(settings.model_copy(update={"feature_saved_replay": True}))
    enable_test_replay(world.app)
    attested = set()

    def verifier(session_id, reference_id, revision, analysis):
        return (session_id, reference_id, revision, analysis.binding.analysis_id) in attested

    world.app.dependency_overrides[get_review_backend] = lambda: SqliteReviewBackend(world.db, verifier)
    return world, attested


def saved(world):
    ref = sequence_json(REFERENCE_ANGLES)
    ref["source"] = "APPROVED_RECORDING"  # Test-only label, never proof of real consent.
    binding = world.reference(sequence=ref, capture_fps=30)
    session_id = world.session(binding)
    attempt = sequence_json(REFERENCE_ANGLES)
    attempt["source"] = "APPROVED_RECORDING"
    response = world.analyse(session_id, sequence=attempt)
    assert response.status_code == 200, response.text
    assert response.json()["data"]["status"] == "ANALYSED"
    response = world.client("trainee").post(f"{API}/sessions/{session_id}/save")
    assert response.status_code == 200, response.text
    return session_id, binding


def request_body(view, *, key="note-1", revision=0, **changes):
    return {
        "action": "NOTE",
        "statement_id": None,
        "text": "Review note",
        "reason": "",
        "analysis_id": view["binding"]["analysis_id"],
        "reference_revision": view["binding"]["reference_revision"],
        "expected_revision": revision,
        "idempotency_key": key,
        "supersedes_id": None,
        **changes,
    }


def attest(world, attested, sid, ref):
    response = world.client("trainee").get(f"{API}/sessions/{sid}/replay")
    assert response.status_code == 200, response.text
    view = response.json()["data"]
    attested.add((sid, ref[0], ref[1], view["binding"]["analysis_id"]))
    return view


def test_authorization_provenance_and_replay(integrated):
    world, attested = integrated
    sid, ref = saved(world)
    replay = f"{API}/sessions/{sid}/replay"
    reviews = f"{API}/sessions/{sid}/reviews"
    for name, status in ((None, 401), ("other_trainee", 404), ("other_supervisor", 404), ("evaluator", 404)):
        response = world.client(name).get(replay)
        assert response.status_code == status, response.text
        response = world.client(name).get(reviews)
        assert response.status_code == (403 if name == "evaluator" else status), response.text
    assert world.client("evaluator").get(reviews).status_code == 403
    assert world.client("trainee").get(replay).status_code == 200
    assert world.client("supervisor").get(replay).status_code == 200
    # A client label alone cannot authorize review.
    assert world.client("supervisor").get(reviews).status_code == 409
    view = attest(world, attested, sid, ref)
    assert world.client("trainee").get(reviews).status_code == 200
    # A valid, attested request isolates the role check from provenance failures.
    denied = world.client("trainee").post(reviews, json=request_body(view))
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "FORBIDDEN"
    assert world.count("reviews") == 0
    assert world.client("supervisor").get(reviews).json()["data"]["revision"] == 0


def test_persistence_retries_conflicts_restart_and_deletion(integrated):
    world, attested = integrated
    sid, ref = saved(world)
    view = attest(world, attested, sid, ref)
    url = f"{API}/sessions/{sid}/reviews"
    supervisor = world.client("supervisor")
    body = request_body(view)
    response = supervisor.post(url, json=body)
    assert response.status_code == 200, response.text
    receipt = response.json()["data"]
    assert supervisor.post(url, json=body).json()["data"] == receipt
    assert supervisor.post(url, json={**body, "text": "different"}).status_code == 409
    assert supervisor.post(url, json=request_body(view, key="stale")).status_code == 409
    statement = view["statements"][0]["statement_id"]
    correction = request_body(
        view,
        key="correct",
        revision=1,
        action="CORRECT",
        statement_id=statement,
        text="Correction",
        reason="Review reason",
    )
    assert supervisor.post(url, json=correction).status_code == 200
    dismissal = request_body(
        view,
        key="dismiss",
        revision=2,
        action="DISMISS",
        statement_id=statement,
        text="",
        reason="Review reason",
    )
    assert supervisor.post(url, json=dismissal).status_code == 200
    assert world.count("reviews") == 3
    restarted = create_app(world.settings)
    restarted.dependency_overrides[get_review_backend] = lambda: SqliteReviewBackend(
        world.db, lambda *args: (args[0], args[1], args[2], args[3].binding.analysis_id) in attested
    )
    with TestClient(restarted) as client:
        login = client.post(
            f"{API}/auth/login",
            json={"login": "supervisor@example.test", "password": "synthetic-test-password"},
        )
        assert login.status_code == 200
        history = client.get(url)
        assert history.status_code == 200, history.text
        assert history.json()["data"]["revision"] == 3
        assert history.json()["data"]["original_statements"] == view["statements"]
    deletion = world.client("trainee").delete(f"{API}/sessions/{sid}")
    assert deletion.status_code == 200, deletion.text
    assert world.count("reviews") == 0
    assert supervisor.get(url).status_code == 404
    assert supervisor.post(url, json=body).status_code == 404


def test_concurrent_revision_and_idempotency(integrated):
    world, attested = integrated
    sid, ref = saved(world)
    view = attest(world, attested, sid, ref)
    url = f"{API}/sessions/{sid}/reviews"
    supervisor = world.client("supervisor")
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(
            pool.map(
                lambda key: supervisor.post(url, json=request_body(view, key=key)),
                ("concurrent-1", "concurrent-2"),
            )
        )
    assert sorted(r.status_code for r in responses) == [200, 409]
    assert world.count("reviews") == 1


def test_retry_rollback_and_binding(integrated):
    world, attested = integrated
    sid, ref = saved(world)
    view = attest(world, attested, sid, ref)
    url = f"{API}/sessions/{sid}/reviews"
    supervisor = world.client("supervisor")
    body = request_body(view)
    assert supervisor.post(url, json={**body, "reference_revision": ref[1] + 1}).status_code == 409
    assert supervisor.post(url, json={**body, "analysis_id": "other-analysis"}).status_code == 409
    assert world.count("reviews") == 0
    with world.db.transaction() as conn:
        conn.execute(
            "CREATE TRIGGER fail_audit BEFORE INSERT ON audit_events "
            "WHEN NEW.action = 'REVIEW_ADDED' BEGIN SELECT RAISE(ABORT, 'test'); END"
        )
    assert supervisor.post(url, json=body).status_code == 503
    assert world.count("reviews") == 0
    with world.db.transaction() as conn:
        conn.execute("DROP TRIGGER fail_audit")
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: supervisor.post(url, json=body), range(2)))
    assert [r.status_code for r in responses] == [200, 200]
    assert responses[0].json()["data"] == responses[1].json()["data"]
    assert world.count("reviews") == 1


def test_receipt_requires_current_assignment_and_trainee_text_stays_private(integrated):
    world, attested = integrated
    sid, ref = saved(world)
    view = attest(world, attested, sid, ref)
    url = f"{API}/sessions/{sid}/reviews"
    supervisor = world.client("supervisor")
    body = request_body(view)
    assert supervisor.post(url, json=body).status_code == 200
    history = world.client("trainee").get(url)
    assert history.status_code == 200, history.text
    assert history.json()["data"]["events"] == []
    assert body["text"] not in history.text
    with world.db.transaction() as conn:
        conn.execute("DELETE FROM assignments WHERE supervisor_id = ?", (world.ids["supervisor"],))
    assert supervisor.get(url).status_code == 404
    assert supervisor.post(url, json=body).status_code == 404
    assert world.count("reviews") == 1
    assert world.client("trainee").get(f"{API}/sessions/{sid}/replay").json()["data"] == view


def test_default_backend_ignores_test_environment(settings, monkeypatch, tmp_path):
    world = World(settings.model_copy(update={"feature_saved_replay": True}))
    enable_test_replay(world.app)
    sid, ref = saved(world)
    view = attest(world, set(), sid, ref)
    import json

    path = tmp_path / "test.json"
    path.write_text(json.dumps([[sid, *ref, view["binding"]["analysis_id"]]]))
    monkeypatch.setenv("P4_TEST_ATTESTATION", str(path))
    # The owner withdraws consent. A test attestation file naming this session must not reopen it.
    assert world.client("trainee").post(f"{API}/sessions/{sid}/consent/revoke").status_code == 200
    url = f"{API}/sessions/{sid}/reviews"
    supervisor = world.client("supervisor")
    assert supervisor.get(url).status_code == 409
    assert supervisor.post(url, json=request_body(view)).status_code == 409
    assert world.count("reviews") == 0


@pytest.mark.parametrize("outcome", ["missing", "rejected", "failed"])
def test_verifier_failure_never_releases_review(integrated, outcome):
    world, attested = integrated
    sid, ref = saved(world)
    view = attest(world, attested, sid, ref)

    def failed(*args):
        raise RuntimeError("test verifier failure")

    verifier = None if outcome == "missing" else (lambda *args: False) if outcome == "rejected" else failed
    world.app.dependency_overrides[get_review_backend] = lambda: SqliteReviewBackend(world.db, verifier)
    url = f"{API}/sessions/{sid}/reviews"
    client = world.client("supervisor")
    expected = 503 if outcome == "failed" else 409
    for response in (client.get(url), client.post(url, json=request_body(view))):
        assert response.status_code == expected, response.text
        assert "landmarks" not in response.text
        assert "original_statements" not in response.text
    assert world.count("reviews") == 0


def test_replay_gate_denies_even_client_labelled_approved(settings):
    from app.replay.consent_gate import require_saved_replay_consent

    world = World(settings.model_copy(update={"feature_saved_replay": True}))
    sid, _ = saved(world)
    url = f"{API}/sessions/{sid}/replay"
    # Both sequences carry the client label APPROVED_RECORDING, but the owner withdrew consent.
    assert world.client("trainee").post(f"{API}/sessions/{sid}/consent/revoke").status_code == 200
    for name in ("trainee", "supervisor"):
        response = world.client(name).get(url)
        assert response.status_code == 503
        assert "landmarks" not in response.text
        assert '"data"' not in response.text
    assert world.client().get(url).status_code == 401
    assert require_saved_replay_consent not in world.app.dependency_overrides
