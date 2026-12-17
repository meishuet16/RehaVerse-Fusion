-- 0003_references_sessions: reference revisions, sessions, landmark sequences, retry keys. Owner: P1.

CREATE TABLE reference_revisions (
    reference_id           TEXT    NOT NULL,
    revision               INTEGER NOT NULL CHECK (revision >= 1),
    exercise_id            TEXT    NOT NULL CHECK (exercise_id IN ('FORWARD_ARM_RAISE', 'SHOULDER_ABDUCTION')),
    approval_status        TEXT    NOT NULL CHECK (approval_status IN ('DRAFT', 'APPROVED', 'WITHDRAWN')),
    name                   TEXT    NOT NULL,
    provenance             TEXT    NOT NULL CHECK (length(provenance) > 0),
    capture_profile        TEXT    NOT NULL,
    quality_config_version TEXT    NOT NULL,
    created_by             TEXT    NOT NULL REFERENCES actors(actor_id),
    created_at             TEXT    NOT NULL,
    approved_by            TEXT    REFERENCES actors(actor_id),
    approved_at            TEXT,
    PRIMARY KEY (reference_id, revision)
);

-- An approved revision can only be withdrawn. A withdrawn revision cannot change at all.
CREATE TRIGGER reference_revisions_approved_immutable
BEFORE UPDATE ON reference_revisions
WHEN OLD.approval_status = 'WITHDRAWN'
  OR (OLD.approval_status = 'APPROVED' AND (
        NEW.approval_status <> 'WITHDRAWN'
        OR NEW.reference_id <> OLD.reference_id
        OR NEW.revision <> OLD.revision
        OR NEW.exercise_id <> OLD.exercise_id
        OR NEW.name <> OLD.name
        OR NEW.provenance <> OLD.provenance
        OR NEW.capture_profile <> OLD.capture_profile
        OR NEW.quality_config_version <> OLD.quality_config_version
        OR NEW.created_by <> OLD.created_by
        OR NEW.created_at <> OLD.created_at
        OR NEW.approved_by IS NOT OLD.approved_by
        OR NEW.approved_at IS NOT OLD.approved_at))
BEGIN
    SELECT RAISE(ABORT, 'approved reference revision is immutable');
END;

-- "status" includes CREATED, which exists before any analysis. Owner of the row is trainee_id.
CREATE TABLE sessions (
    session_id         TEXT    PRIMARY KEY,
    trainee_id         TEXT    NOT NULL REFERENCES actors(actor_id),
    reference_id       TEXT    NOT NULL,
    reference_revision INTEGER NOT NULL,
    exercise_id        TEXT    NOT NULL CHECK (exercise_id IN ('FORWARD_ARM_RAISE', 'SHOULDER_ABDUCTION')),
    status             TEXT    NOT NULL CHECK (status IN
                         ('CREATED', 'ANALYSED', 'SAVED', 'UNASSESSABLE', 'ANALYSIS_INCOMPLETE')),
    created_at         TEXT    NOT NULL,
    saved_at           TEXT,
    FOREIGN KEY (reference_id, reference_revision)
        REFERENCES reference_revisions(reference_id, revision)
);

CREATE INDEX sessions_trainee ON sessions(trainee_id, created_at);

-- Landmarks only, never video. A row belongs to a reference revision or to a session.
CREATE TABLE pose_sequences (
    sequence_id        TEXT    PRIMARY KEY,
    reference_id       TEXT,
    reference_revision INTEGER,
    session_id         TEXT    UNIQUE REFERENCES sessions(session_id) ON DELETE CASCADE,
    data               TEXT    NOT NULL,
    UNIQUE (reference_id, reference_revision),
    FOREIGN KEY (reference_id, reference_revision)
        REFERENCES reference_revisions(reference_id, revision) ON DELETE CASCADE,
    CHECK ((session_id IS NULL) <> (reference_id IS NULL)),
    CHECK ((reference_id IS NULL) = (reference_revision IS NULL))
);

CREATE TRIGGER pose_sequences_immutable
BEFORE UPDATE ON pose_sequences
BEGIN
    SELECT RAISE(ABORT, 'pose sequences are immutable');
END;

-- Retry keys are scoped to actor, operation and resource. Rows go with their session.
CREATE TABLE idempotency_keys (
    actor_id   TEXT NOT NULL REFERENCES actors(actor_id) ON DELETE CASCADE,
    operation  TEXT NOT NULL,
    resource   TEXT NOT NULL,
    key        TEXT NOT NULL,
    body_hash  TEXT NOT NULL,
    session_id TEXT NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (actor_id, operation, resource, key)
);

CREATE INDEX idempotency_keys_session ON idempotency_keys(session_id);
