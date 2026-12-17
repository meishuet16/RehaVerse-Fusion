# P4 Phase 10.11 verification

## Scope and status

Base `bb4c41a` on `feat/p4-production-integration`, fetched main
`4981e06`. Shared v1 is the confirmed integration baseline. P4 remains
**INTEGRATION_PENDING** for live services.

The replay adapter validates the v1 response against validators generated from
the canonical schema, then checks cross-field binding, original frame IDs and
times, masks, gaps, pause endpoints and alignment. It maps supplied values into
the existing replay workspace. The view retains source and version metadata,
including the original masks and gap lists. Bilateral differences use the
supplied angle rows. Range deficit uses the P3 definition on supplied excursions.
No geometry, fuzzy inference, DTW or pause detector is rerun.

The existing MotionMirror query route and Sidebar remain unchanged. The page
shows session identity and reference revision when supplied, both playback
modes, evidence and unavailable states. Supervisor review reuses the same
workspace. Optional review history is accepted only as a separately authorised
response with matching binding and original statements.

`createSharedReplayProvider` binds the authorised session response before
loading its replay. It rejects mismatched identities and unavailable analyses,
passes cancellation through the loaders, and optionally accepts an authorised
review loader. P1 supplies the loaders and the approved projection.

## Integration boundary

The adapter requires a version-matched, approved display projection. It does
not define a world-to-screen transform. The isolated tests supply fixed display
points. No projection is registered in production and no synthetic sessions
are injected into the application.

P1 must deliver server authentication, ownership and supervisor assignment,
saved session and analysis retrieval, immutable reference binding and routing
actions from the completed analysis and My Sessions. P3 and P1 must supply the
approved projection and anatomical edge profile. The current main router does
not register session or replay services, and the frontend auth provider is a
demo account implementation. No live authorization was verified.

Shared v1 contains world landmarks. Before connecting a browser provider, P1
and P3 must agree and implement the minimal versioned display delivery at the
server boundary. Do not send raw world landmarks to the browser just to use
the adapter. The exported adapter is a contract conversion boundary for
isolated tests and coordinated integration. The production page still requires
an authorised provider returning the existing private replay snapshot.
Review history must be fetched only where the server authorises it.

## Checks on 17 December 2026

- `npm run test -- --maxWorkers=2` from frontend — 221 passed in 27 files.
- `npm run typecheck`, `npm run lint`, `npm run build` — passed.
- `node tools/generate-replay-validator.mjs --check` — current.
- `npm audit --omit=dev` — 0 vulnerabilities reported.
- `node tests/poc/verify-responsive.mjs` — headless browser on the isolated
  synthetic PoC showed two columns at 1280 px, one at 390 px, no horizontal
  overflow, and ArrowRight selected the aligned tab.
- `python scripts/export_shared_contract.py --check` — current.
- `python -m pytest tests/contracts/test_shared_contract_v1.py -q` from root
  — 20 passed.
- `python -m pytest tests/replay -q` from backend — 153 passed.

An initial full frontend run exposed a missing unavailable-value message in
Phase 07. The message was restored and the full suite passed on rerun.
These checks use synthetic data. No camera, production service, persistence
or live access acceptance is claimed.
