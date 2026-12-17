-- 0002_identity: local accounts, supervisor assignments and server-side login sessions. Owner: P1.

CREATE TABLE actors (
    actor_id      TEXT PRIMARY KEY,
    login         TEXT NOT NULL UNIQUE,
    role          TEXT NOT NULL CHECK (role IN ('TRAINEE', 'SUPERVISOR', 'EVALUATOR')),
    pseudonym     TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL
);

CREATE TABLE assignments (
    supervisor_id TEXT NOT NULL REFERENCES actors(actor_id) ON DELETE CASCADE,
    trainee_id    TEXT NOT NULL REFERENCES actors(actor_id) ON DELETE CASCADE,
    created_at    TEXT NOT NULL,
    PRIMARY KEY (supervisor_id, trainee_id),
    CHECK (supervisor_id <> trainee_id)
);

-- Only a SHA-256 digest of the cookie token is stored. expires_at is Unix seconds.
CREATE TABLE auth_sessions (
    token_hash TEXT    PRIMARY KEY,
    actor_id   TEXT    NOT NULL REFERENCES actors(actor_id) ON DELETE CASCADE,
    expires_at INTEGER NOT NULL
);

CREATE INDEX auth_sessions_actor ON auth_sessions(actor_id);
