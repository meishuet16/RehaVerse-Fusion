"""Private P4 policy candidate over P1-derived facts, NOT authentication/retrieval.

No repository, route, role header or persisted replay payload. P1 must approve and
derive these facts from authenticated identity and stored resources in one read.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SavedReplayFacts:
    actor_id: str
    role: str
    owner_id: str
    assigned: bool
    session_id: str
    session_status: str
    analysis_id: str
    analysis_session_id: str
    analysis_status: str
    reference_id: str
    reference_revision: int
    analysis_reference_id: str
    analysis_reference_revision: int
    reference_available: bool
    quality_status: str
    deleted: bool = False


@dataclass(frozen=True)
class SavedReplayReadDecision:
    status: str
    reason_codes: tuple[str, ...]
    binding: tuple[str, str, str, int] | None = None
    policy_version: str = "p4-internal-saved-read-v1"


def check_saved_replay_read(facts: SavedReplayFacts) -> SavedReplayReadDecision:
    """Validate private resource policy; never turn a client role into identity."""

    def unavailable(code: str) -> SavedReplayReadDecision:
        return SavedReplayReadDecision("UNAVAILABLE", (code,))

    if not isinstance(facts.actor_id, str) or not facts.actor_id.strip():
        return unavailable("UNAUTHENTICATED")
    if not (
        facts.role == "TRAINEE"
        and facts.actor_id == facts.owner_id
        or facts.role == "SUPERVISOR"
        and facts.assigned is True
    ):
        return unavailable("DENIED")
    if facts.deleted:
        return unavailable("RESOURCE_UNAVAILABLE")
    if not all(
        isinstance(v, str) and v.strip()
        for v in (
            facts.owner_id,
            facts.session_id,
            facts.analysis_id,
            facts.reference_id,
        )
    ):
        return unavailable("MISSING_RESOURCE")
    if facts.reference_available is not True:
        return unavailable("REFERENCE_UNAVAILABLE")
    if (
        facts.analysis_session_id != facts.session_id
        or facts.analysis_reference_id != facts.reference_id
        or type(facts.reference_revision) is not int
        or facts.reference_revision < 1
        or type(facts.analysis_reference_revision) is not int
        or facts.analysis_reference_revision != facts.reference_revision
    ):
        return unavailable("RESOURCE_BINDING_MISMATCH")
    if facts.quality_status != "ASSESSABLE":
        return unavailable("QUALITY_UNAVAILABLE")
    if facts.session_status != "SAVED" or facts.analysis_status != "COMPLETE":
        return unavailable("SAVED_REPLAY_UNAVAILABLE")
    return SavedReplayReadDecision(
        "READY",
        (),
        (facts.session_id, facts.analysis_id, facts.reference_id, facts.reference_revision),
    )
