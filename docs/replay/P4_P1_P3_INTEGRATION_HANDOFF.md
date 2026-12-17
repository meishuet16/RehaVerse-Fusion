> Current shared baseline: [shared contract v1](../contracts/SHARED_INTERFACE_CONTRACT_V1.md) and [decision record](../decisions/OPEN_INTERFACE_DECISIONS.md). Production services remain pending. Earlier notes below are historical.

> **P4 status: INTEGRATION_PENDING — 13 December 2026.** Independent development through Phase 10.10 is complete. See [current status and resume gates](P4_STATUS.md) and [teammate review packet](P4_TEAMMATE_REVIEW.md). Preserve the default pause algorithm and all existing evidence. No further independent development is scheduled. Earlier sections below are historical; P3 implementations now exist, while production services and shared approvals remain pending.

# P4 integration handoff for P1/P3

12 December 2026; Loh Su Ting; Phase 10.1. Local review proposal only: no owner
approval, external communication or shared contract freeze is implied. Current
private implementation/checks: `P4_PHASE10_1_VERIFICATION.md`. D-01–D-08 remain
unapproved in the team decision log. No production integration is authorised here.

## P1: required production boundary

| Required input/service | Proposed semantics to approve |
|---|---|
| Authorised saved retrieval | Authenticated server actor, owner/assignment and approved reference facts; no client role/actor header trusted. Own permitted trainee and assigned supervisor policy needs P1 approval. Apply access before resource disclosure and before cached review retry. |
| Immutable identity binding | Session ID, analysis ID associated with that session, approved reference ID and immutable revision identical to stored analysis. P4 never silently upgrades the reference. |
| Replay read | Proposed GET `/api/v1/sessions/{id}/replay`, existing success/error envelope and shared apiGet/abort. Approved DTO/decoder must carry original frames or minimal render-safe projection, masks, times/IDs, alignment/coverage, supplied pause, provenance/status and producer/config versions. No raw video. Private decoded-view-v1 is not the wire schema. |
| Selection and routes | P1 session list/detail supplies the exact binding. Existing `/motion-mirror` stays. Any `sessionId` query/deep link requires D-06 approval; no synthetic navigation provider. P4 owns feature router; P1 registers it only after auth/storage/DTO approval. |
| Review GET/POST | Authorised current snapshot/history and immutable original statements; assigned supervisor writes note/correct/dismiss only. Bind writes to session/analysis/reference revision, expected review revision, statement/source and idempotency key. P4 private planners/UI are candidates, not live endpoints. Exact URLs/DTOs remain proposals. |
| Atomic transaction/idempotency | Existing DB infrastructure, approved domain migrations and repository. Atomically recheck current authorisation/resource/revision, append server UUID/UTC audit event, advance revision and store idempotency receipt. Same key/payload returns the authorised committed receipt; different payload conflicts. Never treat two successful pure plans as concurrent DB success. |
| Persistence/deletion | FK integrity and immutable analysis/original history; temp-DB round trip, restart, rollback/concurrency and actual refresh must be tested. Approved linked deletion removes replay/review records and prevents cached disclosure; no competing migrations or browser pose storage. |
| Failures | Agree unauthenticated/denied/concealed-missing/deleted/stale revision semantics (D-08). UI supports 401/403/404/409/network/malformed, clears old content and never falls back to synthetic success. A 404 does not prove deletion. |

P1 auth dependency remains comment-only; sessions/retrieval/domain migrations and
public replay/review routes are absent. Infrastructure SQLite is not saved-session
evidence. Once prerequisites arrive, integrate through the existing architecture,
then run actual own/assigned/unassigned access and persistence/deletion acceptance.

## P3: required producer facts

| Required input | Proposed interpretation to approve |
|---|---|
| Bilateral extracted angles | Same exercise/reference profile, channels explicitly LEFT then RIGHT, valid finite degrees; P3 owns geometry. No P4 landmark-to-angle extractor. |
| Original observations | Strictly increasing original frame IDs and elapsed `t_ms`; preserve received unusable frames and timestamps. Sparse IDs alone never imply missing slots. |
| Quality/masks | External ASSESSABLE/UNASSESSABLE facts and configuration version. Agree mask basis in D-03: private candidate uses exact received POSITION plus matching original-ID vector, not sparse-ID array offsets. P4 does not calculate or override the gate. |
| Continuity and missingness | Explicit breaks plus timestamp gap policy derived from ORIGINAL observations before filtering/selection. P4 gap-v1/250 ms is provisional, not calibrated/C0-approved. Agree threshold/config versions, expected slots and usable-ratio denominator; no cadence/slot guessing. |
| Reference excursions | Approved immutable reference ID/revision, per-side positive excursions, exercise/feature/profile provenance and onset/interior convention. Private pause wrapper needs these inputs; do not infer a universal target. |
| Versions | Matching feature, coordinate/profile, pipeline, mask and quality versions; retain pause/DTW configuration snapshots. Mismatch/null data withholds dependent results rather than zero. |
| Skeleton projection | Approved minimal render-safe display projection and edges with explicit joint IDs, orientation/mirroring and source-coordinate/profile metadata. Current private display 0–100 is a proposal, not MediaPipe/world conversion. |
| Fuzzy/source references | Original measured estimates, review priority and fired rule IDs/strength/config, feature/source reference structure and uncertainty. Shared models currently lack the full approved structure; P4 displays supplied values, never recomputes geometry/fuzzy. Optional learned output stays separately gated. |

## D-03 conservative coverage proposal

Default missing-data policy stays reject. Explicit internal exclude retains original
excluded IDs and gap-before IDs, with PARTIAL coverage even at zero angular cost.
Downsampling a valid dense source creates no new observation gaps. Preserve all
original frames for display and gap validation; never pass only selected samples as
if they were the original capture. Numeric path cost is not completeness evidence.

Incomplete leading/trailing coverage is NOT render-ready: backend candidate marks
INCOMPLETE endpoint coverage/PARTIAL alignment and frontend phase/saved validation
rejects that path; original mode may show valid original observations separately.
Interior omissions may be inspected as explicit incomplete discrete pairs in the
private harness with visible gap warnings; they are not approved production partial
alignment. No interpolation or continuous movement across gaps. Team approval is
required to change these production semantics; the shared D-03 log is unchanged.

Difference semantics: both axes show supplied DTW-paired angle differences. The
original-time axis uses attempt timestamps; it does not create same-time unwarped
measurements. Same-time output needs its own valid supplied representation first.

## Exit evidence still needed

Approve C0 shapes/configs/fixtures and owner mappings; then actual temporary domain
DB + server-auth tests, saved GET/review POST, reference revision restore on refresh/
restart, stale/conflict/deletion and linked audit history. Complete team A1 runs,
integrated A2, independently annotated permitted A4 and real A7 checks before claiming
acceptance. P2/P3 must supply A3/A5 evidence and conditional A6/A8 gate decisions.

P4 Design text, diagrams and synthetic PoC evidence are available for group review;
the group Design submission, working webcam PoC, final shared interfaces and teammate
review are not verified complete. No release/optional 3D progression. Loh Su Ting
must verify/explain AI-assisted contributions and confirm the lecturer's policy.

## Phase 10.2 update

See P4_PHASE10_2_VERIFICATION.md and P4_PHASE10_2_REPORT_CONTRIBUTION.md for current
independent evidence. Implementation29ad241; full two-worker256 backend/143 frontend/
9 cross/9 ML passed,2 live skips; default142 pass/1 Overview fail remains open.
Ready now requires complete private replay components; missing parts are incomplete.
Shared decisions and production/A1/A4/A7 blockers remain unapproved/unverified.

## 13 December — continued integration update

P3 is no longer README-only: actual prepare_pair/angle_series/quality/features/
priorities integrated provisionally by P4 (c859fc4). P2 research infrastructure also
merged. See P4_CONTINUED_INTEGRATION.md for current331 backend/188 two-worker frontend,
140ML/9cross passes and3skips. Default frontend187pass/1Overview fail; aggregate
format fails34 teammate files. No all-green claim. P3/P4 synthetic0/1500ms LOW/MEDIUM
and percentile81/74.25/6.75 results are actual, not clinical. Noise misses and slow
motion false pauses retained. Projection/C0/P1auth/domain transactions still blocked.
Actual evidence adapter69b311f, renderer handoff and31 BLOCKED acceptance records
prepared. P1 optional3D ownership subject to team confirmation; P4 adds no3D code.

## Shared v1 integration boundaries

P1 owns session orchestration, server identity, assignment, storage, migrations
and route registration. P3 owns quality, geometry, calibration and fuzzy
reasoning. P4 owns DTW, original-time pause, replay and review.

P1 calls `app.replay.perception_adapter.analyse_perception_pair(reference,
attempt, exercise, config, binding) -> IntegratedReplay` after resolving the
approved reference revision. For prepared results use `prepare_bound_pair` and
`adapt_prepared` with the same inputs. Binding digests detect changes and do not
authorize access. Persist immutable analysis, original IDs and times, masks,
versions and full pause intervals. Save only complete assessable analyses.
Map the shared response to the private `SavedReplayConsumer` provider and
`ReplayWorkspace` view. The contract defines the session and review URLs.
Clear stale content on access loss.

P3's `app.perception.prepare_pair` returns quality, bilateral angle rows and
features. `PreparedPair.priorities(pause)` consumes the actual P4 scalar
PauseResult. Preserve unavailable values and reason codes. Use the bound adapter
for original ID and mask association. Shoulder/elbow/hip IDs are 11/13/23 on the
left and 12/14/24 on the right. P1/P3 supply calibrated vertical and versioned
display projection. The default vertical is null.

The review domain in `app.review.domain` provides `parse_review_command`,
`create_review_plan` and `read_review_audit`. Recheck server-derived actor,
assignment, resource binding and revision inside the P1 transaction. Append the
event and idempotency receipt atomically. Return success only after commit.
Preserve originals and remove linked attempt and review records on authorized
deletion while retaining shared references. The planner does not persist.

Run `python -m pytest tests/contracts/test_shared_contract_v1.py -q` from the
root and `python -m pytest tests/replay/test_perception_integration.py
 tests/replay/test_phase10_10_binding.py -q` from backend. Frontend saved replay
and review tests are `p4-saved-phase08.test.tsx` and `p4-review-phase10.test.tsx`.
These checks use synthetic inputs.

## Session-specific MotionMirror integration

The confirmed shared v1 navigation baseline is `/motion-mirror?sessionId=:id`.
P4 also supports the proposed `/sessions/:sessionId/motion-mirror` parameter
through `MotionMirrorPage` and exports `motionMirrorPath` and
`motionMirrorRoutePattern` from the replay feature. P1 must confirm the final
route and register it in the shared router before links use that path. The
existing query route remains supported. Conflicting or repeated identifiers are
rejected. The Sidebar is unchanged.

P1 should connect the completed analysis action and My Sessions View Replay
action to the chosen route using the saved session ID. The supervisor selection
already uses `ReplayWorkspace` in the MotionMirror tab. Keep that shared player
and evidence presentation when connecting the authorised review queue. A link to
the standalone page can use the same route after P1 confirms it.

The page accepts a `SavedReplayProvider` for integration. P1 must supply the
authenticated, authorised retrieval and approved display projection, resolve
the saved analysis and exact reference revision, and decode them into the
private P4 snapshot. The provider must respect cancellation. The page checks
session identity, snapshot validity and projection provenance, clears old
content on selection changes, and displays safe failure states. It has no
production provider until the service is available. Client validation does not
replace server authorization. No synthetic session is registered in production.

The route tests register a router and use synthetic fixtures only in the test
environment. They cover the three entry-point contracts, query compatibility,
missing and conflicting IDs, loading, rejection, access failures, mismatched
snapshots and stale responses. Actual P1 page links, route registration and
server access require integration verification.
