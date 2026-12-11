-- 0001_initial — Phase 0 infrastructure only.
--
-- Domain tables (actors, references, sessions, pose_sequences, analyses,
-- feedback_statements, reviews, audit_events) are intentionally NOT created
-- yet. They will be added by P1 in reviewed migrations after the interface
-- freeze with P3 and P4. See docs/architecture/DATA_MODEL.md.

CREATE TABLE app_metadata (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

INSERT INTO app_metadata (key, value) VALUES ('contract_schema_version', '1.0');
