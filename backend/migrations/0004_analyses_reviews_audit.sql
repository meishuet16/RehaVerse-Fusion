-- 0004_analyses_reviews_audit: immutable analysis snapshots, statements, review events, audit. Owner: P1.
-- Every table holding session data references sessions with ON DELETE CASCADE, so deleting a
-- session leaves no linked rows. Future session-linked tables (IMU, exports) must do the same.

CREATE TABLE analyses (
    analysis_id  TEXT    PRIMARY KEY,
    session_id   TEXT    NOT NULL UNIQUE REFERENCES sessions(session_id) ON DELETE CASCADE,
    status       TEXT    NOT NULL CHECK (status IN ('ANALYSED', 'UNASSESSABLE', 'ANALYSIS_INCOMPLETE')),
    usable_count INTEGER NOT NULL CHECK (usable_count >= 0),
    total_count  INTEGER NOT NULL CHECK (total_count >= usable_count),
    summary      TEXT    NOT NULL,
    snapshot     TEXT    NOT NULL,
    created_at   TEXT    NOT NULL
);

CREATE TRIGGER analyses_immutable
BEFORE UPDATE ON analyses
BEGIN
    SELECT RAISE(ABORT, 'analyses are immutable');
END;

CREATE TABLE feedback_statements (
    statement_id TEXT    PRIMARY KEY,
    session_id   TEXT    NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    analysis_id  TEXT    NOT NULL REFERENCES analyses(analysis_id) ON DELETE CASCADE,
    position     INTEGER NOT NULL,
    source       TEXT    NOT NULL CHECK (source IN ('MEASURED', 'FUZZY_RULE', 'LEARNED_ESTIMATE')),
    text         TEXT    NOT NULL,
    source_refs  TEXT    NOT NULL,
    uncertainty  TEXT,
    UNIQUE (analysis_id, position)
);

CREATE INDEX feedback_statements_session ON feedback_statements(session_id);

CREATE TRIGGER feedback_statements_immutable
BEFORE UPDATE ON feedback_statements
BEGIN
    SELECT RAISE(ABORT, 'feedback statements are immutable');
END;

-- Append-only. P4 owns the review logic and endpoints; P1 owns this schema.
CREATE TABLE reviews (
    event_id           TEXT    PRIMARY KEY,
    session_id         TEXT    NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    analysis_id        TEXT    NOT NULL REFERENCES analyses(analysis_id) ON DELETE CASCADE,
    reference_revision INTEGER NOT NULL CHECK (reference_revision >= 1),
    reviewer_id        TEXT    NOT NULL REFERENCES actors(actor_id),
    sequence           INTEGER NOT NULL CHECK (sequence >= 1),
    action             TEXT    NOT NULL CHECK (action IN ('NOTE', 'CORRECT', 'DISMISS')),
    statement_id       TEXT    REFERENCES feedback_statements(statement_id) ON DELETE CASCADE,
    text               TEXT    NOT NULL CHECK (length(text) <= 2000),
    reason             TEXT    NOT NULL CHECK (length(reason) <= 1000),
    expected_revision  INTEGER NOT NULL CHECK (expected_revision >= 0),
    idempotency_key    TEXT    NOT NULL,
    fingerprint        TEXT    NOT NULL,
    supersedes_id      TEXT    REFERENCES reviews(event_id) ON DELETE CASCADE,
    version            TEXT    NOT NULL,
    created_at         TEXT    NOT NULL,
    UNIQUE (session_id, sequence),
    UNIQUE (session_id, reviewer_id, idempotency_key)
);

CREATE TRIGGER reviews_append_only
BEFORE UPDATE ON reviews
BEGIN
    SELECT RAISE(ABORT, 'review events are append-only');
END;

-- Action names and opaque ids only. No names, landmarks, note text or request bodies.
CREATE TABLE audit_events (
    event_id   TEXT PRIMARY KEY,
    actor_id   TEXT REFERENCES actors(actor_id) ON DELETE SET NULL,
    session_id TEXT REFERENCES sessions(session_id) ON DELETE CASCADE,
    action     TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX audit_events_session ON audit_events(session_id);
