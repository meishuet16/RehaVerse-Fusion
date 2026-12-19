# P4 Phase 11B-2 — Real backend integration

Status **INTEGRATION_PENDING**. The integration branch includes P1 PR #16 at
5e042644d7edfd34e61808a580042d8993321558. PR #16 and PR #12 have since merged into main at
0579c10270f6abbd319515ea4630aecd30d7b344. This is
integration evidence against that revision, with feature gates preserved.

## Implementation

The saved replay route uses the P1 authenticated session reader and immutable
analysis and reference revision. The P4 consumer validates the shared v1
response. The P4 SQLite review adapter uses P1's database transaction, session
visibility, actor resolution, existing review rows and audit table. Review rows
also hold idempotency receipts. Writes check the expected revision and append
the review and audit record in the same transaction. The existing optional
saved-replay setting gates router registration and remains off by default.

The minimal shared router registration change in backend/app/main.py needs P1
owner review. No shared schema, P1 save lifecycle or P3 quality rules changed.

## Verification and limitations

The HTTP test starts a real TCP server with an isolated SQLite database, logs
in through the actual authentication endpoint, creates and approves a test
reference, analyses and saves a session, retrieves replay, submits a review,
restarts the server, reads the committed review and deletes the session.
Additional SQLite tests cover authorization, concealed resources, immutable
bindings, note/correction/dismissal, idempotent retries, concurrent conflicts
and rollback. The test-only server supplies an attestation bound to synthetic
fixtures. Production has no trusted provenance verifier and fails closed for
review; a client-provided APPROVED_RECORDING label cannot establish consent.

The Edge browser test starts the application and real local HTTP/SQLite
services with synthetic test-only data. It checks My Sessions, replay links,
reload, supervisor navigation and reuse of the replay workspace. The current
P1 profile has no approved display projection or joint edges. Playback, seeking
and synchronized skeleton rendering remain blocked. No production fixture or
synthetic session provider is registered. The browser test uses the existing
demo login UI alongside an actual server login; production auth UI integration
remains subject to PR #17 review.

P1/P3 need to provide a versioned, approved landmark projection and joint
mapping, coordinate and mirroring semantics, and server-verifiable recording
provenance. P1 must also supply independent attempt capture cadence and
expected slot metadata. P1 currently passes reference capture FPS to both
sequence conversions. P4 measures elapsed time from original timestamps.

PR #17 at 89faee4 remains open with changes requested. Its latest revision addresses logout failure, HTTP
errors and save gating in the hook. Capture integration and owner re-review remain
outside this branch. Production acceptance and full playback are unverified.

## Reproduce

From backend with the project virtual environment active:

    python -m pytest tests/review/test_sqlite_integration.py tests/review/test_live_http_workflow.py -q
    python -m pytest -q

From frontend with Node and Edge installed:

    node tests/browser/verify-live-integration.mjs
    npm test
    npm run lint
    npm run typecheck
    npm run check:replay-validator
    npm run build

The browser script accepts P4_PYTHON and P4_BROWSER paths. It uses isolated
temporary storage and checks that its ports are free. The live-server fixture
and test attestation are test-only. No human recordings were collected.

Full local verification passed 558 backend tests and 295 frontend tests across
33 files. Root contract tests passed 34 with 12 live checks skipped. Ruff,
schema and fixture generation checks, P4 producer checks, ESLint, TypeScript,
validator freshness and production build passed. Vite reported the existing
large ModelViewer chunk warning. The full Prettier check still reports
67 pre-existing files. The new browser script passes Prettier.

## Review refresh at 93fa980

The six SQLite tests include assignment revocation before retry, unchanged
replay after review, hidden trainee event text and a default application that
ignores a test attestation file. The trainee still sees the revision count.
P1 must decide whether to disclose that count and which notes or corrections
can be released. No event text is released by default.

Important release blocker for P1. The optional P1 replay handler checks
ownership, assignment and saved binding but can return a stored AnalysisView
without independent server consent verification. The test observes HTTP 200
before test attestation. The projection error prevents playback today and is
not a privacy control. Keep the feature disabled until P1 verifies both
recordings before returning data. The review adapter separately refuses
unverified access. No changes to the P1 lifecycle or replay handler.

Latest run passed 560 backend, 295 frontend, 34 root (12 opt-in skips).
The live browser test passed with the previously described limitations.
Ruff formatting and targeted Prettier initially flagged line endings and
passed after normalization. Full frontend formatting still flags 66 files.
Build succeeded with the ModelViewer size warning. No PR #17 code included.

## PR #41 review remediation

Synced main at 3dd35bf. The only conflict was docs/ai-use.md, which
retains both P2 and P4 disclosures. PR #17 remains open at 2e1a6c7;
its unmerged authentication and Capture changes are excluded. The
current application shell still uses the demo auth UI. Review with P1
when #17 lands.

The POST route calls ReviewService.submit, which enters _context with
write=True. get_current_actor resolves the cookie server-side, and
_context rejects every non-SUPERVISOR role with 403 before loading the
resource. readable_session checks current assignment for supervisors.
The adapter uses the same visibility check for reads and writes. Its
write parameter does not grant permission. The test submits a valid,
attested trainee request and checks FORBIDDEN and zero appended rows.

Verification after main sync: backend 560 passed, frontend 295 passed,
root 34 passed and 12 skipped, ML 163 passed and 5 skipped. ML skips
require the full research environment and PyTorch. Focused review and
HTTP tests passed 7. Schema, fixture and validator freshness, Ruff,
ESLint, typecheck, build, targeted Prettier and Edge live navigation
passed. Full Prettier flags 66 existing files. Build warns about the
ModelViewer chunk. Browser tests use synthetic data and the demo auth
shell alongside server login. Projection, production consent, Capture
integration and full playback remain pending. The feature stays off.

## PR #41 consent remediation

Replay now denies access before returning any stored landmarks until P1
supplies trusted verification. Review denies missing or rejected provenance
and returns 503 if the verifier fails. The test-only overrides allow isolated
synthetic HTTP and browser exercises. Production remains INTEGRATION_PENDING.

## Verification after consent gate

Backend 564 passed. Focused replay and review suite 226 passed, including
10 SQLite review tests. Frontend 295 passed. Root contracts 34 passed,
12 skipped. ML 165 passed, 5 skipped for the full research environment
and PyTorch. Ruff lint and format, schema and fixture checks, replay
validator, ESLint, typecheck and build passed. Edge synthetic HTTP/SQLite
navigation passed with projection unavailable. Full Prettier reports
66 existing files. Build warns about the ModelViewer chunk size.
