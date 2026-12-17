# P4 Phase 10.12A verification

Status **INTEGRATION_PENDING**. The independent API consumer and page wiring are
implemented on `feat/p4-production-integration`. Production saved-session
acceptance remains unverified.

## Implementation

- MotionMirror uses the shared API client for `GET /api/v1/sessions/{id}` and
  `GET /api/v1/sessions/{id}/replay`. The former supplies the expected saved
  binding. Both responses require the shared envelope and canonical v1 schema.
- The existing adapter checks session, analysis, reference revision and exercise
  identity, original frame IDs and timestamps, masks, gaps and alignment.
  Incomplete or rejected data never becomes a ready player. The request lifecycle
  aborts obsolete calls and ignores late results. Unmounting on sign-out or
  changing the current user clears the replay state.
- The shared client extension preserves existing `apiGet` callers. The P4
  `validate_saved_analysis` helper checks a canonical validated analysis against
  trusted facts supplied by P1. It cannot authenticate an actor or retrieve data.
- No movement data is stored in browser storage. No production test provider,
  session repository, router registration, projection or new algorithm was added.
  The current Sidebar and P1 pages are unchanged.

## Checks on 17 December 2026

| Check | Result |
|---|---|
| Frontend `npm run test -- --maxWorkers=2` | 243 passed across 28 files |
| Frontend typecheck, lint, build and replay-validator freshness | Passed |
| Backend `python -m pytest tests/replay -q` | 160 passed |
| Backend `python -m pytest -q` | 359 passed |
| Root `python -m pytest tests/contracts/test_shared_contract_v1.py -q` | 20 passed |
| Ruff check and format for changed backend files | Passed |

HTTP responses, projection and movement fixtures in these tests are isolated
test doubles. They cover deep-link remount, switching, stale responses, logout,
access errors, invalid payloads, missing alignment and incomplete sessions.
They do not establish real authorization, persistence or restart acceptance.

## Production dependencies

- P1 must implement and register authorized session/replay retrieval, resolve
  identity on the server, enforce ownership or supervisor assignment, and bind
  the exact immutable analysis and approved reference revision in a consistent
  read. The current router registers no session or replay route. The frontend
  auth provider still uses demo accounts and cannot establish server identity.
- P1 must deliver the real storage migrations, repositories and restart checks.
  Review and deletion transactions remain outside this phase. Router registration
  and shared navigation require P1 coordination.
- P3 and P1 must supply the approved, version-matched projection and joint/edge
  profile. The page accepts an approved projection when available. Without one,
  a valid response remains unavailable for display. Confirm the permitted
  delivery of landmark data at the server boundary before live use.
- Verify real 401/403/404 concealment, conflicts, user switching, reload and
  persistence against those services. A 404 is treated as unavailable and does
  not establish deletion. No live acceptance result is claimed.

Implementation commits `0946d2c` and `1af9497` contain the policy helper and
consumer respectively. The default and experimental pause algorithms are unchanged.
