# P4 Phase 09 — review backend and audit

12 December 2026. P4-F09/F10/F11, P4-T07–T09, A7. Independent domain work complete
for owner review. Actual authorised API, persistence and linked deletion are blocked;
unit tests do not complete A7. Lecturer instruction/submitted Proposal precede
requirements v0.2 and the proposed roadmap. No shared contract approval invented.

## Repository audit and scope

Branch `feat/p4-motionmirror-qa`, clean start `b006602`, previously verified main
base `411c60821d54d3ffe7b725eccd7043d79fac869c`. Implementation/tests: `41fbb45`.
The following docs commit records this handoff; final Git log gives its actual hash.
No branch recreation or issue number invented. Earlier work preserved.

Actual inspected prerequisites:

- `backend/app/api/deps.py`: CurrentActorDep is still a future comment, not a
  dependency implementation. AUTH_DESIGN explicitly says no authentication exists.
- `backend/app/api/router.py`: review/session routers are not registered; health
  and reference catalogue only. No public review endpoint added.
- `backend/migrations/`: only `0001_initial.sql`. Domain actors/assignments/session/
  analysis/review tables absent; DATA_MODEL remains a proposal.
- P1 Database has real SQLite foreign-key/WAL/BEGIN IMMEDIATE infrastructure, but
  no approved review repository, unique revision/key constraints or deletion flow.
- D-02/D-07/D-08 remain unapproved. No central denial/concealment policy chosen by P4.

Changed files: P4 `backend/app/review/domain.py` and README, existing review tests,
new `backend/tests/test_review_phase09.py`, this evidence/log/contribution/AI-use
documentation. No P1 auth/router/db/migrations, shared models/schema, frontend,
WorkspaceGate, other owner modules or fixtures changed. `_requirements` stays
git-ignored and is not runtime/test input. No fake repository shipped.

## Private domain semantics

Reused the existing immutable planner; version `p4-internal-review-v2` is a private
domain version, not a shared ReviewEvent/API schema freeze. No production v1 records
exist; no silent version migration implemented.

Context now requires server-derived owner, saved analysis/session association and
analysis reference revision. Command binds requested analysis ID and reference
revision independently. Mismatch, deleted/unsaved session and invalid revisions
are rejected. Assigned supervisor is required to plan writes; no broad role bypass.
P1 must authenticate/load context from server data, never client flags.

Private `parse_review_command` rejects unknown/missing fields and client actor,
reviewer, role, timestamp and event-ID fields. Action/body validation remains in
planner. NOTE is general and nonblank; CORRECT needs statement/text/reason; DISMISS
needs statement/reason. Statement must belong to the context's actual analysis.
Internal unapproved bounds: text 2,000 chars, reason 1,000, key 128. No text stripping
or HTML execution; exact plain text preserved for deterministic payload hashing.
No SQL, raw-HTML rendering or note logging added.

Plans and nested commands are frozen. History must be one session/analysis/reference,
complete contiguous server sequence through current revision, unique IDs/actor-key
pairs and supported version; fingerprint/time/binding checks detect inconsistent
history. Fingerprint is a consistency digest, not authentication or a signature.
All current access/resource checks precede retry replay. Same actor/key/exact payload
returns the prior supplied record; changed payload conflicts, new key with stale
expected revision fails. Key scope is actor within bound session/analysis/reference.
P1 must agree matching DB constraints before wiring a repository.

Supersedes can target only the latest action on the same statement, never a general
note. Latest effective action is selected by server sequence, not timestamp; general
notes remain chronological, and originals/audit events remain intact. Server UUID4
and UTC helper `create_review_plan` still produces only an **uncommitted plan**.
It is not an append operation or an HTTP success response.

Private `read_review_audit` permits assigned supervisor audit or owning trainee
read. For the trainee, P1 must explicitly supply permitted event IDs; empty means
no disclosure. An unassigned supervisor, other trainee, anonymous or evaluator is
denied before inspecting history. Saved/resource/revision checks apply to reads.
Read projection includes supplied action/explanation, versions/sequence, effective
flag, UTC time and server-resolved pseudonym. Missing pseudonym says Unavailable;
no fallback actor identity invented. It omits actor IDs, keys and fingerprints.
This is not an approved GET DTO, real authentication or an adopted visibility policy.

## Actual tests

From `backend/`:

```powershell
.venv/Scripts/ruff check app/review tests/test_review_domain.py tests/test_review_phase09.py
.venv/Scripts/python -m pytest tests/test_review_domain.py tests/test_review_phase09.py -q
```

**55 passed**, including **39 new Phase 09 cases** and 16 retained domain cases.
Coverage: forged identity/audit fields, malformed command, wrong analysis/reference/
session binding, deleted/unsaved context, invalid action/blank/oversize explanation,
unknown statement, current permission checks before retry, conflict/stale revision,
actor-scoped keys, UTC/UUID generation, immutable plain text/events, supersedes,
effective audit, tampered history, own/other trainee reads, unassigned reviewer,
pseudonym/metadata projection and absent protected route. No initial test failures.

One prior test's expected error changed: context revision 1 with empty history now
fails INVALID_HISTORY_REVISION rather than STALE_REVISION. A new test separately
verifies stale command against valid complete current history. No failing case removed.

The competing-plan test deliberately demonstrates **both independent plans can
propose sequence 1**. Revalidation against a subsequently committed history rejects
the stale command, but without a P1 atomic transaction this cannot prevent a race.
No fake repository/lock test is reported as real concurrent SQL protection.

Actual TestClient uses the existing temporary infrastructure DB only to assert GET/
POST review paths remain 404 and absent from OpenAPI. This verifies no endpoint was
exposed, not authenticated denial behavior or review save/reload persistence.

Full run: first `backend/.venv/Scripts/ruff check backend scripts tests ml` enforced
separately, then `scripts/test-all.ps1`. Transcript: `evidence/P4_PHASE09_RECHECK.txt`.
**188 backend, 86 frontend, 9 cross-module and 9 ML tests passed; 2 opt-in live smoke
tests skipped.** Ruff lint/format (83 files), frontend lint/format/types/build,
schema and fixture checks passed. Existing environment reports Python 3.13.14,
pytest 9.2.0, Vite 8.4.2/Vitest 5.1.2 on Windows. No dependency changes or screenshots.

## P1 handoff and blocked acceptance

Proposed transaction/handoff checklist is in `backend/app/review/README.md`.
It is prepared locally, not sent or approved. P1 must authenticate, resolve exact
saved analysis/reference and assignment/visibility, then recheck revision/access
inside a transaction, compare-and-append with uniqueness, commit before response,
and roll back all writes on failure. Use parameterised SQL; never edit 0001_initial.
No approved migration/repository interface was independently frozen by P4.

| Remaining task | Status / prerequisite |
| --- | --- |
| Real CurrentActorDep, owning trainee and assignments | BLOCKED — P1 authentication/identity |
| Approved GET/POST fields, limits, source/revision DTO, 403 vs concealed 404 | BLOCKED — D-02/D-07/D-08 and owners |
| Domain tables/new migration and transactional repository | BLOCKED — P1 approval/implementation |
| Authorised POST, own permitted GET and assigned audit GET | BLOCKED — no routes registered |
| Real temporary review DB append/reload/restart | NOT RUN — no domain schema/repository |
| Real two-writer race, commit failure and rollback/orphan checks | NOT RUN — no transaction adapter |
| Missing/deleted resource through actual API | NOT RUN — pure context cases only |
| Linked reviews/analysis/replay deletion, shared reference survival | NOT RUN — P1 deletion transaction absent |
| Retention, withdrawal, export/cache cleanup and permitted trainee disclosures | P1 protocol/owner decision; no sensitive tombstones implemented |

Deletion must remove linked personal records under approved protocol, including
exports/caches, while preserving shared reference for unrelated attempts. Retention
follows eligible withdrawal or within 30 days after assessment as approved; this
phase did not implement a cleanup job or keep personal audit tombstones.

Independent logic ready for review; final A7 and persistent review API are incomplete.
No frontend/Phase 10 work or other queued phase executed in this turn. No push,
merge, external message or human collection. Loh Su Ting must personally verify,
understand and disclose AI-assisted work under actual lecturer policy; no sign-off
or policy approval fabricated.
