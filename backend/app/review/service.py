"""Review orchestration over P1's authenticated, transactional storage boundary.

No storage or identity implementation is provided here. The backend adapter must
serialize writes for a session and roll back on any exception, including commit
failure. It must resolve credentials and authorization from server-owned data.
"""

from __future__ import annotations

from collections.abc import Mapping
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from app.core.errors import AppError
from app.replay.saved_read_policy import has_approved_sequence_sources
from app.review.domain import (
    PlannedReview,
    ReviewAuditEntry,
    ReviewCommand,
    ReviewContext,
    ReviewProblem,
    command_fingerprint,
    create_review_plan,
    read_review_audit,
)

if TYPE_CHECKING:
    from contracts.shared.v1.models import AnalysisView, Binding, Statement


class ReviewStoreUnavailable(Exception):
    """The owning service cannot complete the transaction."""


class ReviewStoreConflict(Exception):
    """The owning service detected a conditional write conflict."""


@dataclass(frozen=True)
class ReviewActor:
    actor_id: str
    role: str
    pseudonym: str | None


@dataclass(frozen=True)
class ReviewResource:
    """Facts from the same authorized storage snapshot, never from the client."""

    session_id: str
    owner_id: str
    assigned: bool
    saved: bool
    deleted: bool
    analysis_id: str
    reference_id: str
    reference_revision: int
    exercise_id: str
    reference_approved: bool
    analysis: AnalysisView
    revision: int


@dataclass(frozen=True)
class ReviewVisibility:
    pseudonyms: Mapping[str, str]
    permitted_trainee_event_ids: frozenset[str]


@dataclass(frozen=True)
class ReceiptScope:
    actor_id: str
    operation: str
    session_id: str
    key: str


@dataclass(frozen=True)
class ReviewReceiptRecord:
    scope: ReceiptScope
    fingerprint: str
    plan: PlannedReview
    reviewer_pseudonym: str | None


@dataclass(frozen=True)
class ReviewHistoryResult:
    binding: Binding
    original_statements: tuple[Statement, ...]
    revision: int
    audit: tuple[ReviewAuditEntry, ...]


@dataclass(frozen=True)
class ReviewReceiptResult:
    binding: Binding
    record: ReviewReceiptRecord


class ReviewTransaction(Protocol):
    def resolve_actor(self, request_context: object) -> ReviewActor | None: ...

    def load_authorized(self, session_id: str, actor: ReviewActor, *, write: bool) -> ReviewResource | None:
        """Return None for missing, deleted or concealed resources."""
        ...

    def load_history(self, session_id: str) -> tuple[PlannedReview, ...]: ...

    def visibility(self, actor: ReviewActor, resource: ReviewResource) -> ReviewVisibility: ...

    def get_receipt(self, scope: ReceiptScope) -> ReviewReceiptRecord | None: ...

    def append_review(self, plan: PlannedReview, *, expected_revision: int) -> None:
        """Compare revision and append without changing original analysis."""
        ...

    def store_receipt(self, receipt: ReviewReceiptRecord) -> None:
        """Enforce uniqueness of actor, operation, session and key."""
        ...


class ReviewBackend(Protocol):
    def transaction(self, *, write: bool) -> AbstractContextManager[ReviewTransaction]:
        """Provide a consistent read or serialized write and commit on exit.

        Writes must lock before authorization and history reads, or provide
        equivalent serializable semantics with retry. Map storage failures to
        ReviewStoreUnavailable and conditional conflicts to ReviewStoreConflict.
        """
        ...


def _error(status: int, code: str, message: str) -> AppError:
    return AppError(code, message, status)


def _domain_error(problem: ReviewProblem) -> AppError:
    if problem.code == "DENIED":
        return _error(403, "FORBIDDEN", "This action is not permitted.")
    if problem.code in {"SESSION_UNAVAILABLE", "SESSION_NOT_SAVED"}:
        return _error(404, "NOT_FOUND", "The requested resource is unavailable.")
    if problem.code in {"IDEMPOTENCY_CONFLICT", "STALE_REVISION", "ANALYSIS_BINDING_MISMATCH"}:
        return _error(409, "CONFLICT", "The review binding or revision changed. Refresh before retrying.")
    if problem.code in {
        "UNKNOWN_STATEMENT",
        "INVALID_SUPERSEDES",
        "INVALID_NOTE",
        "EXPLANATION_REQUIRED",
        "INVALID_ACTION",
        "INVALID_COMMAND",
        "INVALID_REVISION",
        "INVALID_IDEMPOTENCY_KEY",
        "TEXT_TOO_LONG",
        "INVALID_REFERENCE_REVISION",
        "INVALID_FIELDS",
    }:
        return _error(422, "INVALID_DATA", "The review request contains invalid data.")
    return _error(503, "SERVICE_UNAVAILABLE", "Review service is unavailable.")


def _context(tx: ReviewTransaction, request: object, session_id: str, *, write: bool):
    actor = tx.resolve_actor(request)
    if actor is None or not actor.actor_id.strip():
        raise _error(401, "UNAUTHENTICATED", "Sign-in is required.")
    if actor.role not in ({"SUPERVISOR"} if write else {"TRAINEE", "SUPERVISOR"}):
        raise _error(403, "FORBIDDEN", "This action is not permitted.")
    resource = tx.load_authorized(session_id, actor, write=write)
    if (
        resource is None
        or resource.session_id != session_id
        or resource.deleted
        or (actor.role == "TRAINEE" and actor.actor_id != resource.owner_id)
        or (actor.role == "SUPERVISOR" and resource.assigned is not True)
    ):
        raise _error(404, "NOT_FOUND", "The requested resource is unavailable.")
    binding = resource.analysis.binding
    if (
        not resource.saved
        or resource.reference_approved is not True
        or binding.session_id != session_id
        or binding.analysis_id != resource.analysis_id
        or binding.reference_id != resource.reference_id
        or binding.reference_revision != resource.reference_revision
        or binding.exercise_id != resource.exercise_id
        or resource.analysis.prepared.binding != binding
        or resource.analysis.profile.exercise_id != binding.exercise_id
        or resource.analysis.reference_quality.status != "ASSESSABLE"
        or resource.analysis.attempt_quality.status != "ASSESSABLE"
        or not has_approved_sequence_sources(resource.analysis)
    ):
        raise _error(409, "CONFLICT", "The saved analysis or reference binding is unavailable.")
    statements = resource.analysis.statements
    ids = frozenset(statement.statement_id for statement in statements)
    if len(ids) != len(statements):
        raise _error(503, "SERVICE_UNAVAILABLE", "Review service is unavailable.")
    context = ReviewContext(
        session_id,
        resource.analysis_id,
        resource.reference_revision,
        resource.revision,
        resource.saved,
        actor.actor_id,
        actor.role,
        resource.assigned,
        ids,
        resource.owner_id,
        binding.session_id,
        binding.reference_revision,
        resource.deleted,
    )
    return actor, resource, context


class ReviewService:
    def __init__(self, backend: ReviewBackend):
        self.backend = backend

    def history(self, request: object, session_id: str) -> ReviewHistoryResult:
        try:
            with self.backend.transaction(write=False) as tx:
                actor, resource, context = _context(tx, request, session_id, write=False)
                history = tx.load_history(session_id)
                visibility = tx.visibility(actor, resource)
                audit = read_review_audit(
                    context,
                    history,
                    reviewer_pseudonyms=visibility.pseudonyms,
                    permitted_trainee_event_ids=visibility.permitted_trainee_event_ids,
                )
                result = ReviewHistoryResult(
                    resource.analysis.binding, tuple(resource.analysis.statements), resource.revision, audit
                )
            return result
        except ReviewProblem as problem:
            raise _domain_error(problem) from problem
        except (ReviewStoreUnavailable, ReviewStoreConflict) as problem:
            raise _error(503, "SERVICE_UNAVAILABLE", "Review service is unavailable.") from problem

    def submit(self, request: object, session_id: str, command: ReviewCommand) -> ReviewReceiptResult:
        try:
            with self.backend.transaction(write=True) as tx:
                actor, resource, context = _context(tx, request, session_id, write=True)
                history = tx.load_history(session_id)
                scope = ReceiptScope(actor.actor_id, "review.submit", session_id, command.idempotency_key)
                stored = tx.get_receipt(scope)
                fingerprint = command_fingerprint(command)
                if stored is not None and (stored.scope != scope or stored.fingerprint != fingerprint):
                    raise ReviewProblem("IDEMPOTENCY_CONFLICT")
                plan = create_review_plan(context, command, history)
                if stored is not None:
                    if stored.plan != plan or plan not in history:
                        raise ReviewStoreUnavailable("Inconsistent receipt")
                    receipt = stored
                else:
                    if plan in history:
                        raise ReviewStoreUnavailable("Missing committed receipt")
                    receipt = ReviewReceiptRecord(scope, fingerprint, plan, actor.pseudonym)
                    tx.append_review(plan, expected_revision=context.revision)
                    tx.store_receipt(receipt)
                result = ReviewReceiptResult(resource.analysis.binding, receipt)
            return result
        except ReviewProblem as problem:
            raise _domain_error(problem) from problem
        except ReviewStoreConflict as problem:
            raise _error(
                409, "CONFLICT", "The review revision changed. Refresh before retrying."
            ) from problem
        except ReviewStoreUnavailable as problem:
            raise _error(503, "SERVICE_UNAVAILABLE", "Review service is unavailable.") from problem
