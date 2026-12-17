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
