# backend/app/sessions — owner P1 (Wong Jia Hui)

Session lifecycle `CREATED → CAPTURED → ANALYSED → SAVED` (alt. `UNASSESSABLE`,
`ANALYSIS_INCOMPLETE`), the analysis orchestrator, idempotent save, linked deletion,
session-level access control and retention.

**Phase 0:** not implemented; no routes registered.

Orchestrator contract (draft): validate access + reference + exercise → P3
`validate_sequence` → (reject ⇒ persist limited result) → P3 spatial features and
P4 `measure_pause` independently → P3 fuzzy → P4 `align_dtw` → assemble statements →
save atomically. Identities are derived server-side, never from the request body.
