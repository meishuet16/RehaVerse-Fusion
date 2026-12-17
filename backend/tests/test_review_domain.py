from dataclasses import replace
from datetime import UTC, datetime

import pytest

from app.review.domain import ReviewCommand, ReviewContext, ReviewProblem, effective_reviews, plan_review

NOW = datetime(2026, 12, 12, tzinfo=UTC)
CONTEXT = ReviewContext(
    "s1",
    "a1",
    1,
    0,
    True,
    "server-actor",
    "SUPERVISOR",
    True,
    frozenset({"statement1"}),
    "trainee-owner",
    "s1",
    1,
)
COMMAND = ReviewCommand(
    "CORRECT", "statement1", "Corrected description", "Human observation", 0, "key1", "a1", 1
)


def plan(context=CONTEXT, command=COMMAND, history=(), event_id="e1"):
    return plan_review(context, command, history, event_id=event_id, server_time=NOW)


def test_idempotent_append_is_a_plan_not_a_mutation():
    record = plan()
    history = (record,)
    updated = replace(CONTEXT, revision=1)
    assert plan(updated, COMMAND, history) is record
    assert history == (record,)
    assert record.actor_id == CONTEXT.actor_id
    assert record.created_at == NOW
    with pytest.raises(ReviewProblem, match="IDEMPOTENCY_CONFLICT"):
        plan(updated, replace(COMMAND, text="different"), history)
    with pytest.raises(ReviewProblem, match="DENIED"):
        plan(replace(updated, assigned=False), COMMAND, history)


@pytest.mark.parametrize(
    "change,code",
    [
        ({"role": "TRAINEE"}, "DENIED"),
        ({"actor_id": ""}, "DENIED"),
        ({"assigned": False}, "DENIED"),
        ({"saved": False}, "SESSION_NOT_SAVED"),
        ({"statement_ids": frozenset()}, "UNKNOWN_STATEMENT"),
        ({"revision": 1}, "INVALID_HISTORY_REVISION"),
    ],
)
def test_denial_and_context_validation(change, code):
    with pytest.raises(ReviewProblem, match=code):
        plan(replace(CONTEXT, **change))


@pytest.mark.parametrize(
    "change,code",
    [
        ({"action": "DELETE"}, "INVALID_ACTION"),
        ({"text": ""}, "EXPLANATION_REQUIRED"),
        ({"reason": " "}, "EXPLANATION_REQUIRED"),
        ({"text": "x" * 2001}, "TEXT_TOO_LONG"),
        ({"idempotency_key": ""}, "INVALID_IDEMPOTENCY_KEY"),
        ({"statement_id": "other-session"}, "UNKNOWN_STATEMENT"),
        ({"expected_revision": True}, "INVALID_REVISION"),
    ],
)
def test_bad_commands(change, code):
    with pytest.raises(ReviewProblem, match=code):
        plan(command=replace(COMMAND, **change))


def test_general_notes_dismiss_correction_and_effective_history_are_separate():
    first = plan()
    second = plan(
        replace(CONTEXT, revision=1),
        replace(
            COMMAND,
            action="DISMISS",
            text="",
            expected_revision=1,
            idempotency_key="key2",
            supersedes_id="e1",
        ),
        (first,),
        "e2",
    )
    note = plan(
        replace(CONTEXT, revision=2),
        ReviewCommand("NOTE", None, "General note", "", 2, "key3", "a1", 1),
        (first, second),
        "e3",
    )
    assert effective_reviews((note, first, second)) == (second, note)
    assert first.command.text == "Corrected description"
    with pytest.raises(ReviewProblem, match="CROSS_SESSION"):
        plan(history=(replace(first, session_id="other"),))
    with pytest.raises(ReviewProblem, match="DUPLICATE_SEQUENCE"):
        effective_reviews((first, first))
    with pytest.raises(ReviewProblem, match="CROSS_SESSION_HISTORY"):
        effective_reviews((first, replace(second, session_id="other")))


def test_server_time_required_and_supersedes_must_exist():
    with pytest.raises(ReviewProblem, match="SERVER_TIME"):
        plan_review(CONTEXT, COMMAND, (), event_id="e", server_time=NOW.replace(tzinfo=None))
    with pytest.raises(ReviewProblem, match="INVALID_SUPERSEDES"):
        plan(command=replace(COMMAND, supersedes_id="missing"))
