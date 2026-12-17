# backend/app/review — owner P4 (Loh Su Ting); persistence and access with P1

Append-only `ReviewEvent`s (NOTE / CORRECT / DISMISS) on saved analyses; original
computed payloads are never overwritten. Reviewer identity is server-derived;
unassigned reviewers are denied.

**Phase 09:** private pure domain planner and audit projection implemented; no auth,
repository, migration or HTTP routes registered. Unit tests are not final A7 evidence.

`domain.py` uses `p4-internal-review-v2`, not the DRAFT shared ReviewEvent wire shape.
Commands bind analysis ID/reference revision; context independently carries the
stored analysis/session/reference relationship. Server derives actor, assignment,
ownership, saved/deleted state, statement set and review revision. Never construct
this context from client-supplied role/identity flags. `parse_review_command` rejects
unknown fields, including client actor/time/event metadata. Text remains plain text;
internal limits (pending owner approval): text 2,000 characters, reason 1,000,
idempotency key 128. CORRECT/DISMISS require statement/reason; NOTE is general only.

`plan_review` validates complete immutable history, retries only after current access
and resource checks, detects conflicting key/body or stale revision, and proposes
the next sequence. `create_review_plan` supplies UUID4/server UTC metadata but still
returns an uncommitted plan. No application success is returned or stored here.
Fingerprint is a consistency check, not an authentication signature. Existing v1
plans are not silently promoted to v2; no production records/migration exist yet.

`effective_reviews` uses server sequence, not timestamp order: latest statement
action plus chronological general notes. Supersedes must target the latest event
on the same statement; general notes cannot supersede other notes. Full audit stays
intact. `read_review_audit` permits assigned supervisors and own-session trainees;
P1 must explicitly supply permitted trainee event IDs (empty means disclose none).
Pseudonyms come from P1, absent name displays Unavailable. Projection omits actor
IDs, idempotency keys and fingerprints; actual GET shape/disclosure policy pending.

P1 integration checklist (proposed, not an approved repository interface):

- Authenticate and load saved session/analysis/reference, assignment/ownership and
  visibility from server data. D-08 centrally chooses denial/concealment status.
- In one write transaction, recheck access/resource/revision, read complete history,
  plan and compare-and-append with uniqueness for sequence/event/actor-key scope.
  Commit before returning an event; roll back all writes on any error. A pure plan
  does not lock the database and cannot prevent two simultaneous sequence proposals.
- Approve request/response/bounds and a new migration; never edit 0001_initial.sql.
  Use parameterised SQL; no notes in operational logs. P1 registers protected routes.
- Test real identities, temporary domain DB, save/reload/restart, concurrent writes,
  commit failure/rollback and transactional linked deletion. Shared reference must
  survive unrelated attempt deletion; remove linked caches/exports under protocol.

Auth, review/session tables, approved repository/migration, live GET/POST and deletion
are still blocked. See `docs/replay/P4_PHASE09_VERIFICATION.md` for actual evidence.

## Phase 10.12B

`service.py` defines the P1 transaction boundary and reuses the domain planner.
`router.py` prepares the shared-v1 GET and POST routes. P1 must supply the real
backend adapter and register the router after authorization and persistence are
ready. The default dependency returns 503 and no production router is registered.
See `docs/replay/P4_PHASE10_12B_VERIFICATION.md` for the integration requirements
and isolated test results. Database acceptance remains pending.
