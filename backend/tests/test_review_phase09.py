"""Synthetic domain contexts only: no real identities, review DB or auth evidence."""

from dataclasses import FrozenInstanceError, asdict, replace
from datetime import UTC, datetime, timedelta, timezone
from uuid import UUID

import pytest

from app.review.domain import (
    ReviewCommand,
    ReviewContext,
    ReviewProblem,
    create_review_plan,
    effective_reviews,
    parse_review_command,
    plan_review,
    read_review_audit,
)

NOW = datetime(2026, 12, 12, tzinfo=UTC)
CONTEXT = ReviewContext(
    "synthetic-session",
    "synthetic-analysis",
    2,
    0,
    True,
    "server-supervisor",
    "SUPERVISOR",
    True,
    frozenset({"statement"}),
    "server-owner",
    "synthetic-session",
    2,
)
COMMAND = ReviewCommand(
    "CORRECT", "statement", "Human correction", "Reason", 0, "retry-key", "synthetic-analysis", 2
)


def plan(context=CONTEXT, command=COMMAND, history=(), event_id="event-1", now=NOW):
    return plan_review(context, command, history, event_id=event_id, server_time=now)


def audit(context, history, permitted=frozenset()):
    return read_review_audit(
        context,
        history,
        reviewer_pseudonyms={"server-supervisor": "Reviewer test pseudonym"},
        permitted_trainee_event_ids=permitted,
    )


@pytest.mark.parametrize("field", ["reviewer_id", "actor_id", "role", "timestamp", "created_at", "event_id"])
def test_client_cannot_supply_identity_or_server_audit_fields(field):
    with pytest.raises(ReviewProblem, match="INVALID_FIELDS"):
        parse_review_command({**asdict(COMMAND), field: "forged-client-value"})


def test_private_command_parser_round_trip_and_invalid_types():
    assert parse_review_command(asdict(COMMAND)) == COMMAND
    for payload in [{}, {**asdict(COMMAND), "text": None}, {**asdict(COMMAND), "statement_id": []}]:
        with pytest.raises(ReviewProblem):
            parse_review_command(payload)


@pytest.mark.parametrize(
    "change,code",
    [
        ({"deleted": True}, "SESSION_UNAVAILABLE"),
        ({"saved": False}, "SESSION_NOT_SAVED"),
        ({"analysis_session_id": "another-session"}, "ANALYSIS_BINDING_MISMATCH"),
        ({"analysis_reference_revision": 1}, "ANALYSIS_BINDING_MISMATCH"),
        ({"reference_revision": True}, "INVALID_CONTEXT"),
        ({"revision": -1}, "INVALID_CONTEXT"),
    ],
)
def test_saved_context_and_actual_analysis_binding(change, code):
    with pytest.raises(ReviewProblem, match=code):
        plan(context=replace(CONTEXT, **change))


@pytest.mark.parametrize(
    "change,code",
    [
        ({"analysis_id": "another-analysis"}, "ANALYSIS_BINDING_MISMATCH"),
        ({"reference_revision": 1}, "ANALYSIS_BINDING_MISMATCH"),
        ({"reference_revision": True}, "INVALID_REFERENCE_REVISION"),
        ({"action": "UPDATE"}, "INVALID_ACTION"),
        ({"reason": " "}, "EXPLANATION_REQUIRED"),
        ({"reason": "x" * 1001}, "TEXT_TOO_LONG"),
        ({"text": "x" * 2001}, "TEXT_TOO_LONG"),
        ({"idempotency_key": "x" * 129}, "INVALID_IDEMPOTENCY_KEY"),
        ({"statement_id": "foreign-statement"}, "UNKNOWN_STATEMENT"),
    ],
)
def test_bound_command_validation(change, code):
    with pytest.raises(ReviewProblem, match=code):
        plan(command=replace(COMMAND, **change))


def test_plain_text_boundary_limits_and_no_original_mutation():
    original = {"statement": "Original computed description"}
    command = replace(COMMAND, text="<script>alert('test')</script>\n' OR 1=1 --", reason="x" * 1000)
    first = plan(command=command)
    assert first.command.text == command.text  # plain text only, not executed or stripped
    assert original == {"statement": "Original computed description"}
    with pytest.raises(FrozenInstanceError):
        first.sequence = 99
    with pytest.raises(FrozenInstanceError):
        first.command.text = "overwrite"
    assert len(plan(command=replace(COMMAND, text="x" * 2000)).command.text) == 2000


def test_idempotency_is_after_current_authorisation_and_resource_checks():
    first = plan()
    current = replace(CONTEXT, revision=1)
    assert plan(current, COMMAND, (first,)) is first
    for change in [{"assigned": False}, {"role": "TRAINEE"}, {"actor_id": ""}]:
        with pytest.raises(ReviewProblem, match="DENIED"):
            plan(replace(current, **change), COMMAND, (first,))
    with pytest.raises(ReviewProblem, match="SESSION_UNAVAILABLE"):
        plan(replace(current, deleted=True), COMMAND, (first,))
    with pytest.raises(ReviewProblem, match="IDEMPOTENCY_CONFLICT"):
        plan(current, replace(COMMAND, text="Changed body"), (first,))
    with pytest.raises(ReviewProblem, match="STALE_REVISION"):
        plan(current, replace(COMMAND, idempotency_key="new-key"), (first,), "event-2")


def test_same_key_is_actor_scoped_and_server_metadata_is_generated():
    first = plan()
    second = plan(
        replace(CONTEXT, actor_id="other-assigned-supervisor", revision=1),
        replace(COMMAND, expected_revision=1),
        (first,),
        "event-2",
    )
    assert second.sequence == 2
    generated = create_review_plan(CONTEXT, COMMAND, ())
    assert UUID(generated.event_id).version == 4
    assert generated.created_at.utcoffset() == timedelta(0)
    local = NOW.astimezone(timezone(timedelta(hours=8)))
    assert plan(now=local).created_at == NOW


def test_two_concurrent_plans_require_p1_transaction_compare_and_append():
    # Both pure plans can propose sequence 1. This deliberately does NOT claim
    # database concurrency/rollback protection without P1's transaction adapter.
    first = plan()
    competing = replace(COMMAND, text="Competing correction", idempotency_key="competing")
    second = plan(command=competing, event_id="event-2")
    assert first.sequence == second.sequence == 1
    with pytest.raises(ReviewProblem, match="STALE_REVISION"):
        plan(replace(CONTEXT, revision=1), competing, (first,), "event-2")


def test_valid_supersedes_requires_latest_action_on_same_statement():
    first = plan()
    command = replace(
        COMMAND,
        action="DISMISS",
        text="",
        expected_revision=1,
        idempotency_key="dismiss-key",
        supersedes_id=first.event_id,
    )
    second = plan(replace(CONTEXT, revision=1), command, (first,), "event-2")
    assert effective_reviews((second, first)) == (second,)
    with pytest.raises(ReviewProblem, match="INVALID_SUPERSEDES"):
        plan(
            replace(CONTEXT, revision=2),
            replace(COMMAND, expected_revision=2, idempotency_key="third", supersedes_id=first.event_id),
            (first, second),
            "event-3",
        )
    note = replace(
        COMMAND,
        action="NOTE",
        statement_id=None,
        expected_revision=2,
        idempotency_key="general",
        supersedes_id=None,
    )
    third = plan(replace(CONTEXT, revision=2), note, (first, second), "event-3")
    assert effective_reviews((third, second, first)) == (second, third)
    assert first.command.action == "CORRECT"


@pytest.mark.parametrize(
    "change",
    [
        {"sequence": 3},
        {"sequence": True},
        {"fingerprint": "tampered"},
        {"version": "unsupported"},
        {"created_at": NOW.replace(tzinfo=None)},
    ],
)
def test_malformed_audit_history_cannot_be_replayed(change):
    first = replace(plan(), **change)
    with pytest.raises(ReviewProblem, match="INVALID_HISTORY"):
        plan(replace(CONTEXT, revision=1), COMMAND, (first,))


def test_assigned_audit_and_explicitly_permitted_own_trainee_notes_without_private_metadata():
    first = plan()
    current = replace(CONTEXT, revision=1)
    rows = audit(current, (first,))
    assert rows[0].reviewer_pseudonym == "Reviewer test pseudonym"
    assert rows[0].effective and rows[0].action == "CORRECT"
    assert not {"actor_id", "fingerprint", "idempotency_key", "command"} & asdict(rows[0]).keys()
    trainee = replace(current, actor_id=current.owner_id, role="TRAINEE", assigned=False)
    assert audit(trainee, (first,)) == ()  # P1 visibility not guessed
    assert audit(trainee, (first,), frozenset({first.event_id})) == rows
    with pytest.raises(ReviewProblem, match="DENIED"):
        plan(trainee, COMMAND, (first,))
    missing_name = read_review_audit(
        current, (first,), reviewer_pseudonyms={}, permitted_trainee_event_ids=frozenset()
    )
    assert missing_name[0].reviewer_pseudonym == "Unavailable"


@pytest.mark.parametrize(
    "change",
    [
        {"actor_id": ""},
        {"assigned": False},
        {"role": "TRAINEE", "actor_id": "other-owner"},
        {"role": "EVALUATOR"},
    ],
)
def test_read_denial_precedes_history_validation(change):
    with pytest.raises(ReviewProblem, match="DENIED"):
        audit(replace(CONTEXT, **change), (replace(plan(), session_id="foreign"),))


def test_read_requires_saved_matching_resource_and_full_history_revision():
    first = plan()
    with pytest.raises(ReviewProblem, match="SESSION_NOT_SAVED"):
        audit(replace(CONTEXT, saved=False), ())
    with pytest.raises(ReviewProblem, match="INVALID_HISTORY_REVISION"):
        audit(replace(CONTEXT, revision=1), ())
    with pytest.raises(ReviewProblem, match="CROSS_SESSION_HISTORY"):
        audit(replace(CONTEXT, session_id="different", analysis_session_id="different", revision=1), (first,))


def test_no_review_endpoint_is_registered_before_p1_auth_and_schema(client):
    assert not any("/reviews" in path for path in client.app.openapi()["paths"])
    assert client.get("/api/v1/sessions/synthetic-session/reviews").status_code == 404
    assert client.post("/api/v1/sessions/synthetic-session/reviews", json=asdict(COMMAND)).status_code == 404
