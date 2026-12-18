> Current status remains **INTEGRATION_PENDING**. Phase 11B-1 navigation and the
> PR #12 provenance fix are documented in [verification](P4_PHASE11B1_VERIFICATION.md).
> The historical handoff below retains its original baseline.

# P4 integration handoff through Phase 11A

Status **INTEGRATION_PENDING**. Shared Interface Contract v1 is the confirmed
baseline. The current branch is `feat/p4-production-integration`.
The latest fetched `origin/main` was `4981e06` and is an ancestor of this branch.
No merge, push or release is included in this handoff.

## Implementation and commits

| Phase | Delivered | Commits |
|---|---|---|
| 10.10 and earlier | Bounded DTW, original-time pause, 2D playback, evidence and review components. Default pause retained, candidate experimental. | Historical [development log](P4_DEVELOPMENT_LOG.md) and [verification](P4_PHASE10_10_VERIFICATION.md) |
| 10.11 | Shared-v1 runtime validation and adapter, original IDs, times, masks, bindings and supplied evidence | `bb4c41a`, `f18dc3c`, `dd1c590` |
| 10.12A | Authorized session/replay consumer boundary, cancellation and identity checks | `0946d2c`, `1af9497`, `af12fba` |
| 10.12B | Review service and typed router factory, transaction and audit boundary | `21ee349`, `662d060` |
| 10.12C | Review API consumer, queue and selected workspace, shared replay, conflict and retry handling | `bd2990b`, `16f7921`, `ae4cf72` |
| 11A | Producer-consumer regression, opt-in live tests, annotation evaluator and acceptance records | `1996b89`, `2f91c6a`, `c27e7ef` |
| Route correction | Link helper now generates the confirmed `/motion-mirror?sessionId=:id` route | `4dcb606` |

The standalone page accepts the session query and the exported `motionMirrorPath`
helper can be reused by the completed exercise workflow and My Sessions. The
supervisor workspace reuses `ReplayWorkspace` for its selected session. P1 owns
the actual exercise and session page links, which are not yet connected here.
The Sidebar and application shell remain unchanged.

## Production boundaries

- P1 must register the session list, detail, replay and review routes with real
  server identity and ownership or supervisor assignment checks. The current
  OpenAPI exposes only health and exercise endpoints. The UI role gate is not
  server authorization.
- P1 must supply the immutable saved analysis and exact approved reference
  revision, the review transaction adapter, migrations, idempotency receipts,
  concurrency control and linked deletion. Authorization must be checked inside
  each transaction before reading an existing receipt. Preserve original
  automated statements and shared references.
- P1/P3 must deliver the approved versioned display projection, anatomical
  edges and coordinate conventions. The adapter withholds playback without a
  matching projection. Source geometry and quality remain P3 responsibilities.
- Real access, persistence across restart, linked DB/cache/export cleanup and
  camera workflows need the opt-in tests and owner evidence. No synthetic
  fixture, injected callback or isolated transaction establishes acceptance.

The [shared contract](../contracts/SHARED_INTERFACE_CONTRACT_V1.md) defines the
wire shapes and routes. [Decisions](../decisions/OPEN_INTERFACE_DECISIONS.md)
records D-01–D-08. Changes require owner coordination.

## Verification and coverage

The latest full frontend run passed 257 tests across 30 files, with typecheck,
lint, build and validator freshness passing. The route-focused run passed 36
tests. Phase 11A backend tests passed 386; root tests passed 34 with 12 live
checks skipped. Schema and fixture generation checks passed. Full Prettier
still fails on 59 existing files outside the P4 changes. No remote CI result is
claimed.

Appendix B synthetic regression retains 61/106 samples, DTW cost 0 and pause
1500 ms. Historical negative pause experiments remain in the evidence directory.
See [Phase 11A coverage](P4_PHASE11A_COVERAGE.md),
[verification](P4_PHASE11A_VERIFICATION.md) and the
[acceptance procedure](P4_PHASE11A_ACCEPTANCE_PLAN.md). The coverage distinguishes
local checks from blocked P4-F01–F12 and P4-T01–T11 production acceptance.
No A1–A8 signoff or 3D implementation is claimed.

## Archived discussion material

The earlier integration handoff, renderer handoff, report/demo plan and teammate
review packet are preserved in the Git history at `c27e7ef`. Verified local
copies were placed in the ignored `_requirements/p4-archive/through-11a/`.
Technical contracts, tests, verification reports and academic evidence remain
tracked. Historical reports may refer to the archived filenames.

## PR #41 — consent boundary and P3 review

Status INTEGRATION_PENDING. Main 817a4cd is synchronized. PR #17 remains
open at 2e1a6c7 and PR #45 remains draft at 54c8a24. Neither branch is
merged here.

The existing REHAVERSE_FEATURE_SAVED_REPLAY flag defaults to false.
When enabled, the replay route now authenticates and returns 503 until
P1 provides a trusted, resource-bound consent and provenance decision
for both stored recordings. Client source labels cannot unlock it.
The gate is registered at application composition, leaving P1's session
lifecycle unchanged. Review uses the existing transactional adapter.
Missing or rejecting verification denies access, and verifier errors
return service unavailable. Test-only overrides and synthetic attestations
exist exclusively under backend/tests. Supervisor-only writes and current
assignment checks remain enforced.

PR #45 provides frame IDs, timestamps, validity reasons, explicit slot
joining and fixed orthographic projection of WORLD_M joints 11–16 and
23–24. Missing points are omitted and continuity is supplied separately.
The slot schedule must come from P1. P4 requires a matching persisted
projection version, edges, coordinate conventions, binding and original
timestamps for both sequences. P3's profile needs calibration and owner
approval. Missing or incompatible profiles leave playback unavailable.
Review and replay must use the same immutable analysis binding. No
real-camera calibration or production playback has been verified.

P1 must agree and supply consent storage, revocation and verification of
both recordings before replay or review can be enabled. P1 and P3 must
agree the expected-slot schedule, projection profile and saved binding.
PR #17 Capture/auth remains unmerged. P3 and P4 must validate saved
playback and seeking after the approved profile is available. Integration
readiness covers isolated tests only. Production acceptance remains pending.
