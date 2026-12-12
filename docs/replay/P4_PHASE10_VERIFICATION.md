# P4 Phase 10 — supervisor review UI

12 December 2026. P4-F07–F11 / A7. Independent controlled UI and synthetic tests
implemented; actual authentication/review API/persistence acceptance remains blocked.
Lecturer instruction/submitted Proposal precede requirements v0.2 and the roadmap.

## Branch, scope and integration boundary

Branch `feat/p4-motionmirror-qa`, clean start `2999017`, previously verified main
base `411c60821d54d3ffe7b725eccd7043d79fac869c`. Implementation: `272305b`.
The following documentation commit records final checks; final Git log gives its SHA.
No reset, history rewrite, push, merge, invented issue or shared approval.

Reused P4 ReviewPanel/queue, shared Card/Tabs/Button/form tokens and existing
SupervisorWorkspacePage. The page now accepts optional controlled review props
inside its existing task tabs. P1 ReferenceApprovalPanel import/location/data flow
unchanged; WorkspaceGate source and its default denial behavior unchanged. No role
dropdown, fake sign-in or protected record fetch. No backend/auth/router/migration,
shared API/client/schema or teammate source changed.

P4 replay public index now exposes ReplayWorkspace and its private presentation
state type; review consumes that public entry, not replay internals. P4-only review
CSS, private reviewView validator, tests and isolated story added. No dependencies.

Phase 09 audit still applies: CurrentActorDep is comment-only; session/review tables,
assigned-session list, protected GET/POST, transactional repository and deletion
absent. Shared ReviewEvent/source-ref/denial decisions D-02/D-07/D-08 unapproved.
`shared/services/apiClient.ts` was inspected; no live POST adapter was guessed.
P1 must integrate through that existing client after identity/wire approval. The
injected Submit/refresh interfaces below are private UI seams, not a frozen REST API.

## Queue, source identity and replay

Controlled queue states: empty/loading/denied/error/ready. Ready rows explicitly
carry saved state, session/analysis ID and reference revision; malformed/duplicate
rows are withheld. P1 supplies only authorised saved sessions; UI is not an access
control implementation. Selection never fabricates a session. Until selected detail
identity matches, old feedback/replay is hidden. Mismatched analysis/reference gives
an explicit unavailable state. Loading, denied, deleted and errors unmount prior UI.

Selected detail uses Feedback and review / MotionMirror tabs. Replay requires the
same private session/analysis/reference identity key; wrong source shows loading,
not another session's pose. Editor stays mounted but hidden/inaccessible when
checking replay so its draft survives tab navigation; replay unmounts on leaving
its tab and cancels its clock. Source/access changes discard the selection and
its in-memory form state. No browser storage used. Trainee-style own-session view
uses server-provided read-only permission, has no write controls, and displays only
the permitted snapshot supplied by P1. Actual own-session authorisation is blocked.

## Form, confirmations and immutable audit presentation

NOTE/CORRECT/DISMISS use labelled fields, plain text, 2,000/1,000 character limits
matching Phase 09's unapproved internal defaults. Corrections/dismissals need a
valid selected statement, explanation and explicit confirmation. Editing action,
target or body clears confirmation. Dismiss text explains this is not session
deletion. Native controls, focusable detail heading and tab arrows support keyboard.

Expected review revision and reference revision are included in the private draft.
Same unchanged payload retry retains its UUID idempotency token; changed payload
or refreshed revision uses a new one. Pending disables inputs/submission, with a
synchronous busy guard against duplicate submit. AbortSignal and unmount/revision
guards ignore late completions; reference change also resets identity/form.

Success now requires a matching committed receipt: nonempty event ID, same session,
analysis/reference and next review revision. Bare `ok:true`, wrong source/revision
or missing confirmation does not clear text or show Saved. This UI check does not
prove a transaction committed; P1 transport must return this only from an actual
committed/validated server event. No optimistic append to production history.

Confirmed success clears draft, requests refresh, and blocks another submission
until new revision arrives. Network/validation failure retains input. Conflict
blocks stale re-submit and offers refresh while preserving draft; refreshed revision
requires checking the retained action again. Refresh failure is explicit. Denied/
deleted submit clears both review and replay content. No raw error body is shown.

Original automated statement/source/version/uncertainty stays visible; supplied
structured refs show missing sources explicitly. No speculative resolver or link
schema. Human history has HUMAN_NOTE source, pseudonym, timestamp, action/reason,
statement link, superseded marker and server sequence where supplied. History sorts
by supplied sequence, not clock time; missing sequence/link/version is labelled.
Current correction/dismissal is labelled separately without overwriting originals.
React escapes note/statement content; no raw HTML or clinical prescriptions added.

## Actual tests and reproducible story

From `frontend/`:

```powershell
npm test -- tests/p4-review.test.tsx tests/p4-review-phase10.test.tsx tests/p4-phase07.test.tsx
node node_modules/vite/bin/vite.js --config tests/poc/vite.config.ts
```

**46 targeted tests passed**: 18 new Phase 10 cases, 3 retained review cases and
25 Phase 07 regressions. Coverage: queue/selection/metadata mismatch, gate unchanged,
read-only, refs/history/plain text, exact commit receipt, conflict refresh, retry
tokens/double submit, thrown network/manual refresh errors, confirmation, source/
reference/revision change cancellation, late success, draft retention across tabs,
denied/deleted clearing, malformed/oversize input and no browser-storage writes.
Existing success test now supplies an explicit synthetic receipt; correction test
checks confirmation. No failing behavioral test removed or skipped.

Story URL: <http://127.0.0.1:15175/?poc=review>. `tests/poc/ReviewPoc.tsx` is outside
app runtime. Every queue row, reviewer, review timestamp and response is a labelled
test double. Simulated receipts refresh in-memory story history only; nothing is
saved to API/database/browser storage, and reload loses it. The actual synthetic
pause/renderer example reuses public angle experiment data, not human assessment.
No story or fake review records are registered on the protected application route.

Browser: selected synthetic queue, heading focus, native arrow-key tabs with retained
draft, simulated NOTE then confirmed DISMISS, original statement preserved plus
HUMAN_NOTE audit/sequence and read-only state without writes. This verifies UI, not
real saving/authorisation. One Playwright label lookup timed out; fresh accessibility
state and native setValue succeeded. Responsive probe initially found long queue
button overflow (375 px viewport, document width 409); scoped P4 wrapping fixed it.
Recheck: document width 360, no overflowing button/select/textarea/card. Temporary
viewport override reset. Partial native captures may be clipped/scaled:

- `evidence/P4_PHASE10_REVIEW_DESKTOP.jpg`: synthetic original + simulated human audit.
- `evidence/P4_PHASE10_REVIEW_MOBILE.jpg`: narrow story after queue label fix.

Initial validator type annotation error corrected before targeted tests. Full
verification includes a real intermittent failure: Overview's first asynchronous
exercise-list assertion timed out on one rerun (103 passed, 1 failed), after an
earlier 104-pass run. Failed transcript preserved in
`evidence/P4_PHASE10_FAILED_OVERVIEW.txt`. Overview test itself and P1 loader/test
configuration were inspected, not modified; isolated Overview rerun: 4 passed.
It uses lazy route loading and the default findBy timeout. Root cause was not proven;
timing sensitivity remains a limitation, not an application defect claimed fixed.

Implementation commit was made before that failed rerun was inspected. It was not
rewritten; the failure is retained and final checks rerun on the same implementation
before documentation commit. No claim that the failed run was green.

Final full-check output is `evidence/P4_PHASE10_RECHECK.txt`, from independently
enforced first Ruff check then `scripts/test-all.ps1`. Final observed counts and
completion are verified against that transcript before committing this handoff:
**188 backend, 104 frontend, 9 cross-module and 9 ML passed; 2 opt-in live smoke
tests skipped.** Ruff lint/format, frontend lint/format/types/build, schema and
fixture checks passed. Default full rerun passed without changes to Overview or
test timing/configuration. Environment: Python 3.13.14, pytest 9.2.0, Vite 8.4.2,
Vitest 5.1.2 on Windows as reported by tools.
Production bundle isolation scan excludes story title/IDs/pseudonyms/ReviewPoc
markers: no matches. No test records shipped; no test settings or dependencies weakened.

## Blockers and readiness

| Remaining requirement | Status / owner |
| --- | --- |
| Authenticated queue, assignment, own-trainee scope | BLOCKED — P1 identity/list/provider |
| GET/POST/refresh through existing API client | BLOCKED — Phase 09 server endpoints/schema/transport approval |
| Approved wire DTO, commit/retry receipt mapping, source refs | BLOCKED — D-02/D-07/D-08; private UI seam only |
| Actual notes survive refresh/restart | NOT RUN — no persistent review API |
| Real denied/deleted GET/POST and linked cleanup | NOT RUN — P1 auth/deletion transaction absent |
| Final A7 privacy/access/persistence evidence | INCOMPLETE — synthetic UI tests are insufficient |

P1 should supply authorised immutable detail snapshots, exact saved analysis/reference
identity and review revision; map actual committed events and errors to this private
UI after agreed schema; implement server-side access on every read/write. P4 can
then verify real reload/deletion and correct DTO mapping. Handoff prepared locally,
not sent. Stop after Phase 10: no other queued phase, push/merge, external message,
human collection or gate bypass. Loh Su Ting must personally verify/explain and
disclose AI-assisted work under actual lecturer policy; no policy approval fabricated.
