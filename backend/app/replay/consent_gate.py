"""Saved replay opens only for a saved session whose owner has not withdrawn consent."""

from app.api.deps import CurrentActorDep, DatabaseDep
from app.core.errors import AppError
from app.sessions import consent
from app.sessions.access import readable_session


def require_saved_replay_consent(session_id: str, actor: CurrentActorDep, db: DatabaseDep) -> None:
    """Authenticate, check access, then require active consent.

    An actor who may not read the session gets the same 404 as a missing one. A session that is
    not saved yet is left to the route, which answers 409. Neither the feature flag nor a sequence
    source label establishes consent: only the owner's recorded, unwithdrawn consent does.
    """
    with db.connection() as conn:
        session = readable_session(conn, actor, session_id)
        if session["status"] != "SAVED":
            return
        if not consent.is_active(conn, session_id):
            raise AppError("SERVICE_UNAVAILABLE", "Verified replay is unavailable.", status_code=503)
