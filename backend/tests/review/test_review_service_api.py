"""Isolated transaction and HTTP doubles. No production identity or DB is tested."""

import importlib
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from threading import Barrier, Lock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.errors import register_error_handlers
from app.review.router import create_review_router
from app.review.service import (
    ReceiptScope,
    ReviewActor,
    ReviewResource,
    ReviewStoreConflict,
    ReviewStoreUnavailable,
    ReviewVisibility,
)

ROOT = Path(__file__).resolve().parents[3]
SESSION = "synthetic-session"
PATH = f"/api/v1/sessions/{SESSION}/reviews"


class TestTransaction:
    __test__ = False

    def __init__(self, backend):
        self.backend = backend
        self.history = backend.history
        self.receipts = dict(backend.receipts)

    def resolve_actor(self, request):
        # Test-only credential lookup. No production adapter accepts these headers.
        return self.backend.actors.get(request.headers.get("x-test-actor"))

    def load_authorized(self, session_id, actor, *, write):
        resource = self.backend.resource
        assigned = actor.actor_id in self.backend.assigned_actors and self.backend.assigned
        if (
            session_id != SESSION
            or resource.deleted
            or not (assigned or (not write and actor.actor_id == resource.owner_id))
        ):
            return None
        return replace(resource, assigned=assigned)

    def load_history(self, session_id):
        assert session_id == SESSION
        return self.history

    def visibility(self, actor, resource):
        return ReviewVisibility({"supervisor": "Reviewer A"}, self.backend.trainee_visible)

    def get_receipt(self, scope):
        return self.receipts.get(scope)

    def append_review(self, plan, *, expected_revision):
        if expected_revision != len(self.history):
            raise ReviewStoreConflict()
        self.history += (plan,)

    def store_receipt(self, receipt):
        if self.backend.failure == "receipt":
            raise ReviewStoreUnavailable()
        if receipt.scope in self.receipts:
            raise ReviewStoreConflict()
        self.receipts[receipt.scope] = receipt


class TestBackend:
    __test__ = False

    def __init__(self, analysis):
        binding = analysis.binding
        self.resource = ReviewResource(
            session_id=SESSION,
            owner_id="trainee",
            assigned=False,
            saved=True,
            deleted=False,
            analysis_id=binding.analysis_id,
            reference_id=binding.reference_id,
            reference_revision=binding.reference_revision,
            exercise_id=binding.exercise_id,
            reference_approved=True,
            analysis=analysis,
            revision=0,
        )
        self.actors = {
            "supervisor": ReviewActor("supervisor", "SUPERVISOR", "Reviewer A"),
            "other": ReviewActor("other", "SUPERVISOR", "Reviewer B"),
            "trainee": ReviewActor("trainee", "TRAINEE", None),
            "outsider": ReviewActor("outsider", "TRAINEE", None),
        }
        self.assigned = True
        self.assigned_actors = {"supervisor"}
        self.trainee_visible = frozenset()
        self.history = ()
        self.receipts: dict[ReceiptScope, object] = {}
        self.failure = None
        self.lock = Lock()

    @contextmanager
    def transaction(self, *, write):
        # Copy-on-write under a lock simulates the required boundary in tests.
        with self.lock:
            tx = TestTransaction(self)
            if self.failure == "begin":
                raise ReviewStoreUnavailable()
            yield tx
            if write:
                if self.failure == "commit":
                    raise ReviewStoreUnavailable()
                self.history, self.receipts = tx.history, tx.receipts
                self.resource = replace(self.resource, revision=len(self.history))


@pytest.fixture
def api(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))
    models = importlib.import_module("contracts.shared.v1.models")
    data = json.loads((ROOT / "contracts/shared/v1/examples/replay-unavailable.json").read_text())["data"]
    for side in ("reference", "attempt"):
        # Simulated approved wire labels for this isolated transaction double.
        data[side]["source"] = "APPROVED_RECORDING"
        data[side + "_quality"].update(status="ASSESSABLE", valid_mask=[True], reason_codes=[])
    data["statements"] = [
        {
            "statement_id": "statement-1",
            "source": "MEASURED",
            "text": "Original feedback",
            "source_refs": [
                {"kind": "feature", "id": "feature-1", "field": None, "version": "test-v1", "resolved": True}
            ],
            "uncertainty": None,
        }
    ]
    analysis = models.AnalysisView.model_validate(data)
    backend = TestBackend(analysis)
    app = FastAPI()
    register_error_handlers(app)
    app.include_router(create_review_router(lambda: backend), prefix="/api/v1")
    payload = {
        "action": "NOTE",
        "statement_id": None,
        "text": "A note",
        "reason": "",
        "analysis_id": analysis.binding.analysis_id,
        "reference_revision": 1,
        "expected_revision": 0,
        "idempotency_key": "key-1",
        "supersedes_id": None,
    }
    with TestClient(app) as client:
        yield client, backend, payload


def post(client, payload, actor="supervisor"):
    return client.post(PATH, json=payload, headers={"x-test-actor": actor} if actor else {})


def get(client, actor="supervisor"):
    return client.get(PATH, headers={"x-test-actor": actor} if actor else {})


@pytest.mark.parametrize(
    "reference,attempt",
    [
        ("APPROVED_RECORDING", "CAMERA"),
        ("CAMERA", "APPROVED_RECORDING"),
        ("CAMERA", "CAMERA"),
        ("SYNTHETIC", "APPROVED_RECORDING"),
        ("APPROVED_RECORDING", "SYNTHETIC"),
        ("SYNTHETIC", "SYNTHETIC"),
        (None, "APPROVED_RECORDING"),
        ("APPROVED_RECORDING", "UNKNOWN"),
    ],
)
def test_review_rejects_unverified_sources_before_read_or_write(api, reference, attempt):
    client, backend, payload = api
    original = backend.resource.analysis
    analysis = original.model_copy(
        update={
            "reference": original.reference.model_copy(update={"source": reference}),
            "attempt": original.attempt.model_copy(update={"source": attempt}),
        }
    )
    backend.resource = replace(backend.resource, analysis=analysis)
    assert get(client).status_code == 409
    assert post(client, payload).status_code == 409
    assert not backend.history and not backend.receipts
    assert backend.resource.analysis.reference.source == reference
    assert backend.resource.analysis.attempt.source == attempt


def test_note_correction_dismissal_and_original_evidence(api):
    client, backend, payload = api
    original = backend.resource.analysis.model_dump()
    note = post(client, payload)
    assert note.status_code == 200
    assert note.json()["data"]["reviewer_pseudonym"] == "Reviewer A"
    correction = {
        **payload,
        "action": "CORRECT",
        "statement_id": "statement-1",
        "text": "Correction",
        "reason": "Source review",
        "expected_revision": 1,
        "idempotency_key": "key-2",
    }
    corrected = post(client, correction)
    assert corrected.status_code == 200
    dismissal = {
        **correction,
        "action": "DISMISS",
        "text": "",
        "reason": "Insufficient evidence",
        "expected_revision": 2,
        "idempotency_key": "key-3",
        "supersedes_id": corrected.json()["data"]["event_id"],
    }
    assert post(client, dismissal).status_code == 200
    history = get(client).json()["data"]
    assert history["revision"] == 3
    assert [e["action"] for e in history["events"]] == ["NOTE", "CORRECT", "DISMISS"]
    assert history["original_statements"] == original["statements"]
    assert backend.resource.analysis.model_dump() == original
    assert get(client, "trainee").json()["data"]["events"] == []
    backend.trainee_visible = frozenset({backend.history[0].event_id})
    assert len(get(client, "trainee").json()["data"]["events"]) == 1


@pytest.mark.parametrize(
    "changes,status",
    [
        ({"action": "CORRECT", "statement_id": "unknown", "reason": "reason"}, 422),
        ({"analysis_id": "other"}, 409),
        ({"reference_revision": 2}, 409),
        ({"expected_revision": 1}, 409),
        ({"actor_id": "spoof"}, 422),
        ({"role": "SUPERVISOR"}, 422),
        ({"created_at": "2026-01-01T00:00:00Z"}, 422),
        ({"action": "DISMISS", "statement_id": "statement-1", "reason": ""}, 422),
        ({"idempotency_key": " "}, 422),
        ({"supersedes_id": "event"}, 422),
    ],
)
def test_invalid_requests_do_not_write(api, changes, status):
    client, backend, payload = api
    assert post(client, {**payload, **changes}).status_code == status
    assert not backend.history and not backend.receipts


def test_access_rechecked_before_receipt_and_concealment(api):
    client, backend, payload = api
    assert post(client, payload).status_code == 200
    assert post(client, payload, None).status_code == 401
    assert get(client, None).status_code == 401
    assert post(client, payload, "trainee").status_code == 403
    assert post(client, payload, "other").status_code == 404
    assert get(client, "outsider").status_code == 404
    backend.assigned = False
    assert post(client, payload).status_code == 404
    assert get(client).status_code == 404
    backend.resource = replace(backend.resource, deleted=True)
    assert get(client, "trainee").status_code == 404
    assert post(client, payload).status_code == 404


def test_idempotency_and_stale_revision(api):
    client, backend, payload = api
    first = post(client, payload).json()["data"]
    assert post(client, payload).json()["data"] == first
    assert post(client, {**payload, "text": "Changed"}).status_code == 409
    assert post(client, {**payload, "idempotency_key": "other"}).status_code == 409
    assert len(backend.history) == len(backend.receipts) == 1


def test_keys_are_actor_scoped_and_old_receipts_survive_later_revisions(api):
    client, backend, payload = api
    first = post(client, payload).json()["data"]
    backend.assigned_actors.add("other")
    second = post(client, {**payload, "expected_revision": 1}, "other")
    assert second.status_code == 200
    assert second.json()["data"]["event_id"] != first["event_id"]
    assert post(client, payload).json()["data"] == first
    assert len(backend.history) == len(backend.receipts) == 2


@pytest.mark.parametrize(
    "changes",
    [
        {"analysis_id": "other"},
        {"reference_id": "other"},
        {"reference_revision": 2},
        {"exercise_id": "SHOULDER_ABDUCTION"},
        {"reference_approved": False},
        {"saved": False},
    ],
)
def test_untrusted_or_unavailable_stored_binding_fails_closed(api, changes):
    client, backend, payload = api
    backend.resource = replace(backend.resource, **changes)
    assert post(client, payload).status_code == 409
    assert get(client).status_code == 409
    assert not backend.history and not backend.receipts


def test_missing_or_corrupt_receipt_does_not_create_a_second_event(api):
    client, backend, payload = api
    assert post(client, payload).status_code == 200
    scope, receipt = next(iter(backend.receipts.items()))
    backend.receipts[scope] = replace(receipt, plan=replace(receipt.plan, event_id="wrong"))
    assert post(client, payload).status_code == 503
    backend.receipts.clear()
    assert post(client, payload).status_code == 503
    assert len(backend.history) == 1


@pytest.mark.parametrize("failure", ["begin", "receipt", "commit"])
def test_unavailable_or_failed_transaction_rolls_back(api, failure):
    client, backend, payload = api
    backend.failure = failure
    assert post(client, payload).status_code == 503
    assert not backend.history and not backend.receipts
    backend.failure = None
    assert post(client, payload).status_code == 200


@pytest.mark.parametrize("same_key", [True, False])
def test_concurrent_requests_with_serialized_test_boundary(api, same_key):
    client, backend, payload = api
    barrier = Barrier(2)

    def submit(key):
        barrier.wait(timeout=5)
        response = post(client, {**payload, "idempotency_key": key})
        return response.status_code, response.json()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(submit, ["key-1", "key-1" if same_key else "key-2"]))
    assert sorted(status for status, _ in results) == ([200, 200] if same_key else [200, 409])
    if same_key:
        assert results[0][1]["data"] == results[1][1]["data"]
    assert len(backend.history) == len(backend.receipts) == 1


def test_default_router_fails_closed_and_production_is_unregistered(api):
    app = FastAPI()
    register_error_handlers(app)
    app.include_router(create_review_router(), prefix="/api/v1")
    with TestClient(app) as client:
        assert get(client).status_code == 503
    from app.main import app as production

    with TestClient(production) as client:
        assert get(client).status_code == 404
