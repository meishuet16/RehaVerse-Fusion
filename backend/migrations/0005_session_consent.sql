-- 0005_session_consent: consent to saved replay and supervisor review, recorded when the trainee
-- saves an attempt and revocable by that trainee. Owner: P1 (issue #49).
-- One row per saved session. The row goes with the session (delete, expiry, retention).
-- Sessions saved before this migration have no row and so stay closed to replay and review.

CREATE TABLE session_consents (
    session_id      TEXT PRIMARY KEY REFERENCES sessions(session_id) ON DELETE CASCADE,
    consent_version TEXT NOT NULL,
    granted_by      TEXT NOT NULL REFERENCES actors(actor_id),
    granted_at      TEXT NOT NULL,
    revoked_at      TEXT
);
