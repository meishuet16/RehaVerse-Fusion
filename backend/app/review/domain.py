"""P4-private immutable review planning. NOT auth, persistence or a shared API.

Context must eventually come from P1's server-side resource/identity checks. This
pure planner cannot ensure atomicity: P1 must lock/check revision/commit in a real
transaction before any endpoint is safe. No fake repository is shipped here.
"""

import hashlib
import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from uuid import uuid4

REVIEW_VERSION = "p4-internal-review-v2"


class ReviewProblem(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class ReviewContext:
    session_id: str
    analysis_id: str
    reference_revision: int
    revision: int
    saved: bool
    actor_id: str
    role: str
    assigned: bool
    statement_ids: frozenset[str]
    owner_id: str
    analysis_session_id: str
    analysis_reference_revision: int
    deleted: bool = False


@dataclass(frozen=True)
class ReviewCommand:
    action: str
    statement_id: str | None
    text: str
    reason: str
    expected_revision: int
    idempotency_key: str
    analysis_id: str
    reference_revision: int
    supersedes_id: str | None = None


@dataclass(frozen=True)
class PlannedReview:
    event_id: str
    session_id: str
    analysis_id: str
    reference_revision: int
    actor_id: str
    sequence: int
    created_at: datetime
    command: ReviewCommand
    fingerprint: str
    version: str = REVIEW_VERSION


def parse_review_command(payload: Mapping[str, object]) -> ReviewCommand:
    """Private command shape only; reject client identity/audit fields, never ignore them."""
    required = {
        "action",
        "statement_id",
        "text",
        "reason",
        "expected_revision",
        "idempotency_key",
        "analysis_id",
        "reference_revision",
    }
    if not isinstance(payload, Mapping) or not required <= payload.keys():
        raise ReviewProblem("INVALID_FIELDS")
    if payload.keys() - required - {"supersedes_id"}:
        raise ReviewProblem("INVALID_FIELDS")
    command = ReviewCommand(**payload)
    _check_command_types(command)
    return command


def _check_command_types(command: ReviewCommand) -> None:
    if not all(
        isinstance(v, str)
        for v in (
            command.action,
            command.text,
            command.reason,
            command.idempotency_key,
            command.analysis_id,
        )
    ) or any(
        v is not None and not isinstance(v, str)
        for v in (
            command.statement_id,
            command.supersedes_id,
        )
    ):
        raise ReviewProblem("INVALID_COMMAND")
    if type(command.reference_revision) is not int or command.reference_revision < 1:
        raise ReviewProblem("INVALID_REFERENCE_REVISION")


def _check_context(context: ReviewContext) -> None:
    if context.deleted:
        raise ReviewProblem("SESSION_UNAVAILABLE")
    if context.saved is not True:
        raise ReviewProblem("SESSION_NOT_SAVED")
    if (
        not all(
            isinstance(v, str) and v.strip()
            for v in (
                context.session_id,
                context.analysis_id,
                context.actor_id,
                context.owner_id,
            )
        )
        or type(context.reference_revision) is not int
        or context.reference_revision < 1
        or type(context.revision) is not int
        or context.revision < 0
    ):
        raise ReviewProblem("INVALID_CONTEXT")
    if (
        context.analysis_session_id != context.session_id
        or type(context.analysis_reference_revision) is not int
        or context.analysis_reference_revision != context.reference_revision
    ):
        raise ReviewProblem("ANALYSIS_BINDING_MISMATCH")


def command_fingerprint(command: ReviewCommand) -> str:
    return hashlib.sha256(json.dumps(asdict(command), sort_keys=True).encode()).hexdigest()


def _ordered_history(history: tuple[PlannedReview, ...]) -> tuple[PlannedReview, ...]:
    if len({record.sequence for record in history}) != len(history):
        raise ReviewProblem("DUPLICATE_SEQUENCE")
    if len({(r.session_id, r.analysis_id, r.reference_revision) for r in history}) > 1:
        raise ReviewProblem("CROSS_SESSION_HISTORY")
    ordered = tuple(sorted(history, key=lambda record: record.sequence))
    if (
        [r.sequence for r in ordered] != list(range(1, len(history) + 1))
        or len({r.event_id for r in history}) != len(history)
        or len({(r.actor_id, r.command.idempotency_key) for r in history}) != len(history)
        or any(
            type(r.sequence) is not int
            or not r.event_id.strip()
            or not r.actor_id.strip()
            or r.version != REVIEW_VERSION
            or r.fingerprint != command_fingerprint(r.command)
            or r.command.analysis_id != r.analysis_id
            or r.command.reference_revision != r.reference_revision
            or r.created_at.tzinfo is None
            or r.created_at.utcoffset() is None
            for r in history
        )
    ):
        raise ReviewProblem("INVALID_HISTORY")
    return ordered


def plan_review(
    context: ReviewContext,
    command: ReviewCommand,
    history: tuple[PlannedReview, ...],
    *,
    event_id: str,
    server_time: datetime,
) -> PlannedReview:
    """Propose an append, or replay same actor/key/payload after authorisation.

    Text limits are internal design defaults, pending D-02/D-08 review. Exceptions
    carry domain codes, not a unilateral 403/404 policy. Inputs never mutated.
    """
    if not context.actor_id or context.role != "SUPERVISOR" or context.assigned is not True:
        raise ReviewProblem("DENIED")
    _check_context(context)
    _check_command_types(command)
    if command.analysis_id != context.analysis_id or command.reference_revision != context.reference_revision:
        raise ReviewProblem("ANALYSIS_BINDING_MISMATCH")
    if command.action not in {"NOTE", "CORRECT", "DISMISS"}:
        raise ReviewProblem("INVALID_ACTION")
    if type(command.expected_revision) is not int or command.expected_revision < 0:
        raise ReviewProblem("INVALID_REVISION")
    if not command.idempotency_key.strip() or len(command.idempotency_key) > 128:
        raise ReviewProblem("INVALID_IDEMPOTENCY_KEY")
    if len(command.text) > 2000 or len(command.reason) > 1000:
        raise ReviewProblem("TEXT_TOO_LONG")
    if command.action == "NOTE":
        if not command.text.strip() or command.statement_id is not None:
            raise ReviewProblem("INVALID_NOTE")
    elif command.statement_id not in context.statement_ids:
        raise ReviewProblem("UNKNOWN_STATEMENT")
    elif not command.reason.strip() or (command.action == "CORRECT" and not command.text.strip()):
        raise ReviewProblem("EXPLANATION_REQUIRED")
    if any(
        r.session_id != context.session_id
        or r.analysis_id != context.analysis_id
        or r.reference_revision != context.reference_revision
        for r in history
    ):
        raise ReviewProblem("CROSS_SESSION_HISTORY")
    ordered = _ordered_history(history)
    if len(ordered) != context.revision:
        raise ReviewProblem("INVALID_HISTORY_REVISION")
    fingerprint = command_fingerprint(command)
    for record in ordered:
        if record.actor_id == context.actor_id and record.command.idempotency_key == command.idempotency_key:
            if record.fingerprint != fingerprint:
                raise ReviewProblem("IDEMPOTENCY_CONFLICT")
            return record
    if command.expected_revision != context.revision:
        raise ReviewProblem("STALE_REVISION")
    if command.supersedes_id is not None:
        superseded = next((r for r in history if r.event_id == command.supersedes_id), None)
        latest = next((r for r in reversed(ordered) if r.command.statement_id == command.statement_id), None)
        if (
            command.statement_id is None
            or superseded is None
            or superseded is not latest
            or superseded.command.statement_id != command.statement_id
        ):
            raise ReviewProblem("INVALID_SUPERSEDES")
    if not event_id.strip() or any(r.event_id == event_id for r in history):
        raise ReviewProblem("INVALID_EVENT_ID")
    if server_time.tzinfo is None or server_time.utcoffset() is None:
        raise ReviewProblem("SERVER_TIME_REQUIRED")
    return PlannedReview(
        event_id,
        context.session_id,
        context.analysis_id,
        context.reference_revision,
        context.actor_id,
        context.revision + 1,
        server_time.astimezone(UTC),
        command,
        fingerprint,
    )


def effective_reviews(history: tuple[PlannedReview, ...]) -> tuple[PlannedReview, ...]:
    """Latest server-sequence action per statement, plus general notes in sequence."""
    ordered = _ordered_history(history)
    latest: dict[str, PlannedReview] = {}
    notes = []
    for record in ordered:
        if record.command.statement_id is None:
            notes.append(record)
        else:
            latest[record.command.statement_id] = record
    return tuple(sorted(notes + list(latest.values()), key=lambda record: record.sequence))


def create_review_plan(
    context: ReviewContext,
    command: ReviewCommand,
    history: tuple[PlannedReview, ...],
) -> PlannedReview:
    """Generate server metadata, still only a plan: no persistence/success response."""
    return plan_review(context, command, history, event_id=str(uuid4()), server_time=datetime.now(UTC))


@dataclass(frozen=True)
class ReviewAuditEntry:
    event_id: str
    session_id: str
    analysis_id: str
    reference_revision: int
    sequence: int
    created_at: datetime
    reviewer_pseudonym: str
    action: str
    statement_id: str | None
    text: str
    reason: str
    supersedes_id: str | None
    effective: bool
    version: str


def read_review_audit(
    context: ReviewContext,
    history: tuple[PlannedReview, ...],
    *,
    reviewer_pseudonyms: Mapping[str, str],
    permitted_trainee_event_ids: frozenset[str],
) -> tuple[ReviewAuditEntry, ...]:
    """Server-context read policy, not authentication or an approved GET DTO.

    P1 must decide which own-session events a trainee may see. Default disclosure
    cannot be inferred from role alone. No actor IDs, keys or fingerprints in view.
    """
    supervisor = context.role == "SUPERVISOR" and context.assigned is True
    owner = context.role == "TRAINEE" and context.actor_id == context.owner_id
    if not context.actor_id or not (supervisor or owner):
        raise ReviewProblem("DENIED")
    _check_context(context)
    ordered = _ordered_history(history)
    if len(ordered) != context.revision:
        raise ReviewProblem("INVALID_HISTORY_REVISION")
    if any(
        (r.session_id, r.analysis_id, r.reference_revision)
        != (
            context.session_id,
            context.analysis_id,
            context.reference_revision,
        )
        for r in ordered
    ):
        raise ReviewProblem("CROSS_SESSION_HISTORY")
    effective_ids = {r.event_id for r in effective_reviews(ordered)}
    return tuple(
        ReviewAuditEntry(
            r.event_id,
            r.session_id,
            r.analysis_id,
            r.reference_revision,
            r.sequence,
            r.created_at.astimezone(UTC),
            reviewer_pseudonyms.get(r.actor_id, "Unavailable"),
            r.command.action,
            r.command.statement_id,
            r.command.text,
            r.command.reason,
            r.command.supersedes_id,
            r.event_id in effective_ids,
            r.version,
        )
        for r in ordered
        if supervisor or r.event_id in permitted_trainee_event_ids
    )
