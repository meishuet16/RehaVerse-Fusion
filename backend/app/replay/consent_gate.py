"""Saved replay remains closed until P1 supplies trusted consent verification."""

from app.api.deps import CurrentActorDep
from app.core.errors import AppError


def require_saved_replay_consent(actor: CurrentActorDep) -> None:
    """Authenticate first, then deny until the owner supplies a resource-bound verifier.

    Neither the feature flag nor a sequence source label establishes consent.
    P1 must verify both stored recordings and current consent before returning data.
    """
    raise AppError("SERVICE_UNAVAILABLE", "Verified replay is unavailable.", status_code=503)
