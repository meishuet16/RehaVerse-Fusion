# P4 Phase 08 — saved replay integration handoff

12 December 2026; Loh Su Ting; branch `feat/p4-motionmirror-qa`.
Verified main foundation: `411c60821d54d3ffe7b725eccd7043d79fac869c`.
Phase start: `56f9b53`; backend policy/tests: `bcf36ae`; frontend consumer/tests:
`e891ec5`. Later independent phases already present were preserved.

**Actual saved replay milestone: BLOCKED.** P4-F08/F10/F11 and A1/A2/A7 have
independent contract-test evidence below, not completed integrated acceptance.
Lecturer instruction and submitted Proposal remain authoritative; verified ignored
requirements v0.2 and the supplied Phase 08 roadmap guided this work. No shared
interface has been approved or frozen by P4.

## Repository audit and independent work

P1 `backend/app/api/deps.py` still contains only a CurrentActorDep comment.
The global router registers health/reference, not sessions or replay. Sessions
remain a README skeleton; migrations contain infrastructure 0001 only. Existing
SQLite FK/WAL/BEGIN IMMEDIATE infrastructure does not supply domain persistence.
There is no authorised P1 saved-record retrieval to consume. Existing WorkspaceGate
and `/motion-mirror` no-session behavior remain unchanged.

`app/replay/saved_read_policy.py` is a pure PRIVATE policy candidate over trusted
server-derived facts. It checks own trainee/assigned supervisor, eligibility,
analysis association, reference availability and exact revision; denial precedes
resource disclosure. It withholds binding on failures. `COMPLETE` is an internal
fact convention, not a change to shared Analysis. P1 must approve and derive facts
from authenticated identity/stored resources; this function does not authenticate,
query a DB, define HTTP denial semantics or protect a public endpoint.

`SavedReplayConsumer` accepts controlled selection and an injected provider. Its
private decoded-view format validates session/analysis/reference/revision, matching
producer versions, render-safe sequences, original timestamps, canonical alignment,
supplied pause and difference association. Existing P4 playback and validators are
reused. No geometry, quality gate or pause measurement is repeated. Null pause stays
unavailable; incomplete/rejected views are explicit. Raw-video/unknown top-level and
input fields are rejected; this is not a complete approved wire DTO or decoder.

The selected four-field binding controls request identity. Session changes clear
old playback before effects; pending requests abort, late responses are ignored,
retry clears old data, unmount clears pending work. Empty/loading/401/403/404/409/
network/malformed states are explicit. A 404 remains ambiguous; deleted text needs
an explicit provider failure. There is no pose browser storage or synthetic fallback.
The real shared apiGet envelope/AbortSignal/ApiError path is exercised with mocked
fetch and a test-only URL, not a registered server endpoint.

Changes are confined to P4 replay modules/tests and P4 documentation. No shared
client/schema/router, auth, migration, session navigation or P3 producer was edited.
No production URL/query adapter or fake-role service was added. No new dependency.

## Verification and limitations

Targeted commands (from backend/frontend respectively):

```powershell
.venv/Scripts/python -m pytest tests/replay/test_phase08_saved_policy.py
npm test -- tests/p4-saved-phase08.test.tsx tests/p4-request.test.ts tests/p4-phase07.test.tsx
```

Backend: 19 passed. Frontend: 46 passed, including 19 new Phase 08 cases.
Synthetic fixtures/test doubles cover authorised fact candidates, denials, missing/
deleted/reference missing, incomplete/rejected, revision mismatch, malformed inputs,
error mapping, stale races, abort/retry, and both replay modes with the same revision
and original-time pause. The absent endpoint's 404/OpenAPI test proves non-exposure
only, not real access security. No real user/session records are used.

Initial TypeScript narrowing/test-spy typing errors were corrected. Two assertions
incorrectly required completed requests to abort on unmount; corrected to verify
pending-request abort plus late-response suppression. No assertion timeout increased.

The default full run failed on the existing Overview first-load timeout: 122 frontend
passed, one failed. Failure retained in `evidence/P4_PHASE08_FAILED_OVERVIEW.txt`.
No commit was made while that result was unresolved. An unchanged frontend run with
`--maxWorkers=2` passed all 123 tests. The full script then passed using a temporary
worker environment override (restored afterwards), without changing tests/config:

```powershell
backend/.venv/Scripts/ruff check backend scripts tests ml
# Require successful native exit before continuing.
$previousWorkers = $env:VITEST_MAX_WORKERS
try {
  $env:VITEST_MAX_WORKERS = '2'
  ./scripts/test-all.ps1
} finally {
  if ($null -eq $previousWorkers) { Remove-Item Env:VITEST_MAX_WORKERS }
  else { $env:VITEST_MAX_WORKERS = $previousWorkers }
}
```

Actual full evidence: `evidence/P4_PHASE08_RECHECK.txt` ends in “All checks passed.”
242 backend, 123 frontend, 9 cross-module and 9 ML passed; 2 opt-in live tests skipped.
Ruff lint/format (87 files), schema/fixture checks, frontend lint/format/types/build
passed. Ruff lint was also checked independently of the aggregate script. Default
parallelism stability remains unresolved; resource contention is a hypothesis, not
a proven root cause or P1 fix. This is a two-worker full pass, not a default-run pass.

## Local P1/P3 handoff and remaining decisions

| Dependency / proposal | Required owner action before real integration |
|---|---|
| D-03 masks/indexing | P1/P3 approve original IDs, received positions, expected slots and masks |
| D-06 selection | P1 supply actual list/detail selection and approved deep link; `sessionId` query remains proposed |
| D-07 DTO/schema | Approve exact stored analysis/reference revisions, statuses, source/profiles/config versions and minimal render-safe points |
| D-08 identity/access | P1 provide authenticated actor, assignment/ownership, concealment/error policy and deletion/revision behavior |
| Domain storage | P1 approved migrations/repository and authorised retrieval using existing transaction infrastructure |
| P3 producers | Approved coordinates/display mapping, geometry, quality facts, masks and fixtures; no P4 substitute |
| Test stability | Coordinate existing Overview lazy-load timeout under default workers; no P1 test edits made |

Proposed GET `/api/v1/sessions/{id}/replay` should carry exact session/analysis/
reference revision, both original sequences or minimal render-safe derived points,
masks/timestamps, alignment, supplied pause, source provenance, statuses and versions;
no raw video. This is a review proposal, not an approved schema. The private frontend
snapshot is a decoded view, not that server response. P1/P3 must settle profile
compatibility and incomplete/partial semantics; the private backend policy currently
withholds incomplete records conservatively. P1 owns router registration. A future
approved P4 adapter must use shared apiGet and validate/decode actual saved data.

Not run: actual authorised GET, own/assigned/unassigned server integration, approved
temp-domain-DB round trip, reload/restart persistence, real reference-version restore,
linked deletion, or complete A1/A7. No claim of actual saved sessions loading either
mode. No Phase 08 screenshots/browser run, clinical/experimental evidence or human
collection. Handoff is local only; no teammate message or approval implied.

Stop here: no next phase, push, merge or force-push. Real Phase 08 integration must
wait for the listed prerequisites. AI assistance and contribution recorded in the
existing ledgers; Loh Su Ting must personally verify/explain the work and confirm
permitted use against the lecturer policy. No personal verification is implied.
