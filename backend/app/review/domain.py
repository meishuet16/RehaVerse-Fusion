"""P4-private immutable review planning. NOT auth, persistence or a shared API.

Context must eventually come from P1's server-side resource/identity checks. This
pure planner cannot ensure atomicity: P1 must lock/check revision/commit in a real
transaction before any endpoint is safe. No fake repository is shipped here.
"""

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime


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


@dataclass(frozen=True)
class ReviewCommand:
    action: str
    statement_id: str | None
    text: str
    reason: str
    expected_revision: int
    idempotency_key: str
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
    if not context.actor_id or context.role != "SUPERVISOR" or not context.assigned:
        raise ReviewProblem("DENIED")
    if not context.saved:
        raise ReviewProblem("SESSION_NOT_SAVED")
    if not context.session_id or not context.analysis_id or context.reference_revision < 1:
        raise ReviewProblem("INVALID_CONTEXT")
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
    fingerprint = hashlib.sha256(json.dumps(asdict(command), sort_keys=True).encode()).hexdigest()
    for record in history:
        if record.actor_id == context.actor_id and record.command.idempotency_key == command.idempotency_key:
            if record.fingerprint != fingerprint:
                raise ReviewProblem("IDEMPOTENCY_CONFLICT")
            return record
    if command.expected_revision != context.revision:
        raise ReviewProblem("STALE_REVISION")
    if any(record.sequence >= context.revision + 1 for record in history):
        raise ReviewProblem("INVALID_HISTORY_REVISION")
    if command.supersedes_id is not None:
        superseded = next((r for r in history if r.event_id == command.supersedes_id), None)
        if superseded is None or superseded.command.statement_id != command.statement_id:
            raise ReviewProblem("INVALID_SUPERSEDES")
    if not event_id or any(r.event_id == event_id for r in history):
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
    if len({record.sequence for record in history}) != len(history):
        raise ReviewProblem("DUPLICATE_SEQUENCE")
    if len({(r.session_id, r.analysis_id, r.reference_revision) for r in history}) > 1:
        raise ReviewProblem("CROSS_SESSION_HISTORY")
    ordered = sorted(history, key=lambda record: record.sequence)
    latest: dict[str, PlannedReview] = {}
    notes = []
    for record in ordered:
        if record.command.statement_id is None:
            notes.append(record)
        else:
            latest[record.command.statement_id] = record
    return tuple(sorted(notes + list(latest.values()), key=lambda record: record.sequence))
