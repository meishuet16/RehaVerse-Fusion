# P4 Phase 11B-1 — Navigation verification

The branch is `feat/p4-production-integration`. The Sidebar, application shell,
route registration and shared contracts are unchanged.

## Navigation

* My Sessions reads the shared `GET /api/v1/sessions` envelope, validates the
  list and displays a MotionMirror link for each saved session. Review status
  is not supplied by this list, so the review filters report it as unavailable.
* Review Queue opens the existing supervisor workspace. Selecting a saved
  session exposes its existing MotionMirror tab and a standalone replay link.
  Both use the selected session identity and the existing replay components.
* Replay links use `motionMirrorPath` and preserve the originating page and
  query for the return link. Direct links fall back to My Sessions.
* Capture currently has no completed-analysis or save workflow and no saved
  session ID. Its replay action stays disabled. The reusable
  `CompletedAnalysisReplayAction` accepts the ID returned by a successful save
  when P1 connects that workflow. No session IDs are fabricated.

## Verification

From `frontend` on Windows with Node 24.14.0

```text
node tests/browser/verify-navigation.mjs
npm run test -- --maxWorkers=2
npm run typecheck
npm run lint
npm run build
```

Edge browser navigation passed at 1280 × 900 using the real application shell
and isolated HTTP doubles. The test clicks Capture, My Sessions, the selected
replay and return link, Review Queue, References and the selected supervisor
MotionMirror tab and standalone link. It also reloads the selected review.
The default application has no approved display projection, so the browser
test verifies the unavailable replay state. The isolated component tests cover
the completed-analysis link with a supplied test ID, access failures,
invalid lists, cancellation and return paths.

The full frontend suite passed 266 tests across 31 files. Typecheck, lint and
build passed. An initial suite run failed two controlled review tests because
the new link required a router in router-free component tests. The link was
moved to the connected workspace and the full suite then passed.

## Production dependencies

The backend OpenAPI paths were checked from `backend` with

```powershell
& .\.venv\Scripts\python.exe -c "from app.main import app; print('\n'.join(sorted(app.openapi()['paths'])))"
```
Only exercises and health routes were registered. P1 must register authorized
session, replay and review services and connect the capture save workflow.
P1/P3 must supply the approved display projection. The existing demo sign-in
does not establish server identity. Real session loading, authorized review,
playable replay and persistence remain unverified. No production records or
synthetic production providers were added.

P1 owns the minimal Capture and My Sessions page changes and should review
them alongside the existing navigation. No production acceptance is claimed.

## PR #12 provenance review fix

[The inline finding](https://github.com/meishuet16/RehaVerse-Fusion/pull/12#discussion_r4957874504)
identified that the adapter treated every non-synthetic sequence as approved,
while the review consumer only rejected synthetic input. CAMERA carries no
server-verified consent or approval fact in shared v1.

Both reference and attempt must be APPROVED_RECORDING for saved replay and
review eligibility. SYNTHETIC remains explicitly synthetic and CAMERA remains
unverified. Neither can open saved playback or submit a review. Missing or
invalid sources fail validation. The adapter preserves source labels and
withholds playback and feedback for unverified inputs. The backend saved-read
and review policies enforce the same rule after authorization, binding and
quality checks. Synthetic PoC players remain isolated and labelled.

P1 must verify provenance and consent in the authorized server-side capture
and storage workflow before assigning APPROVED_RECORDING. P1 and P3 still
need the approved display projection and joint mapping. Real session and
review routes, identity, transactions and linked deletion remain pending.
The shared v1 contract is unchanged. Status remains INTEGRATION_PENDING.

The final working-tree verification passed 282 frontend tests, 423 backend
tests and 34 root contract/integration tests with 12 skipped. The source
matrix covers both sides, mixed sources, invalid labels, blocked review
submission and inconsistent snapshot labels. Ruff, frontend lint and
typecheck, build, targeted formatting, schema and validator freshness checks
passed. Edge navigation passed with isolated HTTP doubles. The full frontend
format check previously reported 59 existing files. Live acceptance remains
unverified. An initial snapshot initialization error and two synthetic producer
expectations failed during development and were corrected before the final run.
