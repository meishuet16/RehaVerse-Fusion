# P4 Phase 10.1 — hardening verification

12 December 2026, Asia/Kuala_Lumpur. Owner Loh Su Ting.
Branch `feat/p4-motionmirror-qa`; reviewed/start commit
`913db0133cfa24ee8fd34522780fde643260b17a`; main foundation `411c608`.
Original lecturer instruction/proposal and ignored requirements v0.2 re-read;
source documents unchanged. This is independent P4 hardening, not team acceptance.

## A/B: verified temporal and endpoint defects

The supplied 0/100/1600/1700 ms, 0/45/45/90 degree input was reproduced with
all continuity flags true. Before the fix, default alignment did not reject it;
pause was unavailable. New regression run against the old code failed 13 cases
(including absent proposed fields), retained in `evidence/P4_PHASE10_1_BACKEND_RED.txt`.

Root cause: DTW inspected producer flags only; track filtering then overwrote gap
metadata. The frontend additionally treated spacing of selected DTW pairs as source
observation gaps even when full original observations were dense and valid.

Added P4-private observation-gap-v1 and DTW-config-v2. The provisional default is
250 ms, not clinically calibrated or approved C0 policy; equality is allowed,
strictly greater is a gap. Original observations are scanned BEFORE filtering or
selection. Sparse IDs do not imply missing capture slots. Default reject stays
conservative; explicit exclude produces PARTIAL coverage, original excluded IDs and
gap-before IDs, even when angular cost is zero. No missing movement is interpolated.
Pause and candidate alignment must use the same configured maximum gap; mismatches
are unavailable. Pause uses the same default and retains its original-time logic.

The numerical kernel runs only after source checks; deliberate downsampling is not
new missing data. Frontend prefix counts inspect every original interval, including
unselected gaps, and handle repeated mappings without inventing elapsed motion.
Custom maximum gap is passed consistently through original/phase/saved validation.
Saved views containing internal gaps must be explicitly incomplete, never ready.

Endpoint root cause: explicit backend exclusion covered usable endpoints while
frontend expected original endpoints. Under the conservative D-03 proposal,
backend candidate now marks endpoint coverage INCOMPLETE and alignment PARTIAL,
with a specific reason. The diagnostic path remains available for internal tests;
it is NOT render-ready. Frontend phase and saved validation continue rejecting it,
with a visible reason and independent original replay where valid. No partial
production endpoint alignment or shared schema change is enabled.

Actual backend-generated synthetic cases are retained in
`evidence/P4_PHASE10_1_PRODUCER_CASES.json` and consumed by TypeScript regression
tests. Four frames with only original IDs 1/2 usable are explicitly reproduced.
Additional cases cover interior exclusion, timestamp gaps and deliberate selection
of 3 out of 31 valid observations. This is producer/consumer evidence for private
logic, not a PoseSequence adapter, real geometry or approved response DTO.

Targeted backend `tests/replay`: 120 passed; frontend hardening/Phase07/Phase08:
53 passed with two workers. Typecheck/lint passed. First full script exposed two old
sampling tests that assumed large gaps were valid; preserved in
`evidence/P4_PHASE10_1_FAILED_SAMPLING.txt`. Selection fixtures now explicitly use
continuous nonuniform times or an explicit test-only gap bound; default gap rejection
and all original selection assertions remain tested. The old large-gap exemption
in angle regression was removed, strengthening default rejection.

After correction, separate Ruff lint and full `scripts/test-all.ps1` passed with
temporary `VITEST_MAX_WORKERS=2`, restored afterwards; raw transcript
`evidence/P4_PHASE10_1_TEMPORAL_FULL.txt`. Appendix B remains 61/106 samples,
zero DTW raw cost, 46 repeated reference mappings and pause 1500 ms. No camera,
clinical or final A4 evidence is inferred. Additional tasks/checks recorded below.

## C: difference plot semantics

Confirmed original-axis differences were supplied DTW-paired values indexed by
attempt timestamps, not same-time unwarped differences. Labels, accessible plot
names and table headers/captions now explicitly say DTW-paired; phase mode explains
that phase spacing does not preserve movement speed. Signed/absolute values are
estimates, not medical correctness/recovery scores. Missing measurements/nulls
remain unavailable with no invented numeric points or geometry calculation.
Tests retain repeated attempt mappings and verify original-time vs phase seeking,
unavailable modes, disabled null rows and no null plot segments. No true same-time
series is added because no approved supplied representation exists.

Command from frontend: `npm test -- tests/p4-hardening-phase10-1.test.tsx
tests/p4-phase07.test.tsx --maxWorkers=2`: 37 passed; transcript
`evidence/P4_PHASE10_1_DIFFERENCES.txt`. Frontend lint, format, typecheck and build
also passed before the corresponding implementation commit. Original application
styling and shared UI unchanged. Temporal/endpoint implementation: `c96cbb2`.

## D: test instability investigation

Historical Phase08/Phase10 Overview failure transcripts were read and preserved.
No failing test was deleted/skipped and no timeout/semantic assertion was weakened.
Actual runs this phase (logs in `evidence/`, all prefixed `P4_PHASE10_1_`):

| Run / command from frontend | Actual outcome |
|---|---|
| Baseline `npm test`, reviewed code | 119 passed / 4 failed: Overview first two, app-shell first route, P4 heavy interaction; `DEFAULT_BASELINE.txt` |
| `npm test -- tests/overview.test.tsx` | 4 passed; `OVERVIEW_FOCUSED.txt` |
| Two repeated `npm test` before query optimisation | Each 133 passed / 2 failed: Overview first load and P4 heavy interaction; `DEFAULT_REPEAT_1/2.txt` |
| Profiling isolated 106-row component | Five role-step queries 368.787 ms vs exact button-text queries 13.384 ms; role-Play 58.382 ms vs exact aria-label 28.090 ms; `QUERY_PROFILE.txt` |
| `npm test -- tests/p4-phase07.test.tsx --reporter=verbose` after query change | 25 passed; heavy interaction 770 ms; `P4_FOCUSED.txt` |
| Two sequential `npm test` after query change | Each 134 passed / 1 failed, ONLY Overview first load; P4 interaction passed both; `DEFAULT_AFTER_QUERY_1/2.txt` |

The first two repeat runs overlapped a lint/types/build process and are not controlled
resource-isolation experiments. The two after-query runs did not overlap another
new test/lint/build command. An existing local PoC Vite server was left untouched.
The profile harness is preserved as `QUERY_PROFILE_SOURCE.txt`; it is diagnostic
source, not part of the normal test suite or runtime. First probe incorrectly
looked for Play text on an icon button and failed; corrected to its actual aria-label
(failure retained in `QUERY_PROFILE_SETUP_FAILURE.txt`). Measurements are local
query overhead, not product performance targets or proof of Overview root cause.

Safe P4-owned improvement: targeted exact-text/aria-label button lookup avoids
enumerating accessible names for all 106 table buttons. Target accessible name is
still asserted; the same keyboard/click/seek/pause/tab/source-change/unmount behavior
and result checks remain. No P1/shared code, timeouts, fake timers or worker config
was edited. Added backend comparison of generated private producer cases against
the committed consumer fixture, preventing stale producer/consumer evidence.

Inspected lazy AppRoutes, Overview/ExerciseCatalog/useApiResource, test utils/setup,
fetch lifecycle, worker configuration, P4 clock/request cleanup and timer usage.
Route import and catalog retrieval are asynchronous; setup unmounts and restores
mocks/globals, default Vitest file isolation remains enabled. P4 tests use injected
deterministic schedulers and explicitly check cancellation; no new global fake timer
or mock leakage was found. This audit is not proof that every isolation issue is absent.

Installed Vitest default run worker calculation is availableParallelism minus one:
12 available CPUs here imply 11 workers. Host memory inventory is about 7.19 GiB total,
1.01 GiB free at one snapshot (`ENVIRONMENT.json`). Repeated default logs show costly
per-file jsdom startup. Resource contention/async cold-load scheduling is plausible;
it is NOT a verified Overview root cause. Worker limits only demonstrate a passing
execution configuration. The exact unresolved blocker is Overview's first
findByRole deadline under default suite concurrency. No P4 production fix is justified
by the evidence. P1 should instrument lazy import, fetch-start/resolve and render
timings under the failing default environment, then approve any route/test/setup or
shared worker-budget change; do not just raise timeouts. No external message sent.

Default frontend stability remains OPEN. Production integration/release is blocked;
independent P4 hardening continues under the explicitly documented test environment.

## Final verification of implementation

Separate command `backend/.venv/Scripts/ruff check backend scripts tests ml` passed.
From repository root, saved/restored the previous VITEST_MAX_WORKERS environment,
set it temporarily to 2 and executed `./scripts/test-all.ps1`. Native command exit
was inspected: 0; transcript `evidence/P4_PHASE10_1_FINAL_FULL.txt`.
256 backend, 135 frontend, 9 cross-module and 9 ML passed; 2 opt-in live tests
skipped. Ruff format (89 Python files), schema/fixture checks, frontend lint/format/
types/build all passed. No pinned dependency, shared config or schema changed.
This is a two-worker full pass; the default-run Overview failure remains unresolved.
Remote CI was not queried and is not claimed green.

14 new backend and 12 new frontend regression cases are included in those totals.
The focused backend run of 120 preceded the extra producer-artifact consistency
case; final full backend includes it. Fresh actual synthetic Appendix B output is
`evidence/P4_PHASE10_1_APPENDIX_B.json`; no previous transcript was replaced.
No browser screenshot, camera recording, adult participant study, independent
real-camera annotation, actual authorisation or domain DB integration ran here.

Reproduction from repository root (restore the caller's worker environment):

```powershell
backend/.venv/Scripts/ruff check backend scripts tests ml
if ($LASTEXITCODE -ne 0) { throw 'Ruff lint failed' }
$previousWorkers = $env:VITEST_MAX_WORKERS
try {
  $env:VITEST_MAX_WORKERS = '2'
  ./scripts/test-all.ps1
} finally {
  if ($null -eq $previousWorkers) { Remove-Item Env:VITEST_MAX_WORKERS }
  else { $env:VITEST_MAX_WORKERS = $previousWorkers }
}
```

Targeted backend command from backend: `.venv/Scripts/python -m pytest tests/replay -q`.
Frontend checks: `npm run lint`, `npm run format:check`, `npm run typecheck`,
`npm run build`. Default repeats are plain `npm test` with no worker environment
override; final full script uses the temporary override above. Query profile command:
`npm test -- tests/p4-query-profile.test.tsx --reporter=verbose --silent=false`, using
the preserved diagnostic source; diagnostic test was removed after profiling.

## Changed files, commits and readiness

All production/test paths below are P4-owned. Additional changed files are P4 docs,
contribution/AI ledgers and raw evidence under `docs/replay/evidence/`.

| Location | Files modified/added |
|---|---|
| backend/app/replay | angle_dtw.py, angle_pause.py, track_alignment.py, candidate_adapter.py, observation_policy.py (new), README.md |
| backend/tests/replay | test_phase02_dtw.py, test_phase04_candidate.py, test_phase10_1_hardening.py (new) |
| backend/tests | test_replay_angles.py, test_replay_sampling.py |
| frontend/src/features/replay/components | ComparisonPlayer.tsx, OriginalReplayPlayer.tsx, DifferencePlot.tsx, EvidencePanel.tsx |
| frontend/src/features/replay/lib | originalTimeline.ts, phaseTimeline.ts, savedReplaySnapshot.ts, suppliedDifferences.ts, observationPolicy.ts (new) |
| frontend/tests | p4-phase07.test.tsx, p4-hardening-phase10-1.test.tsx (new) |

Implementation commits: `c96cbb2` temporal/endpoint; `bb00b4f` difference semantics;
`805a397` query/producer-fixture regression. Final documentation commit follows in
git history. No commit history rewrite, push, merge or branch change in this phase.

A/B/C/E/F independently executable tasks complete. D investigation and safe P4
improvement complete; exact Overview cause/fix remains BLOCKED on P1 coordination.
Current QA summary: `P4_QA_AND_RELEASE_STATUS.md`; concise owner handoff:
`P4_P1_P3_INTEGRATION_HANDOFF.md`; design input: `P4_DESIGN_CONTRIBUTION.md`.
P4 Design text/diagrams and synthetic PoC are ready for group review, but group PDF,
team webcam PoC, shared approval/review and submission are not verified complete.

Remaining decisions: D-01 pause/reference inputs, D-02 structured features/pause/
source refs, D-03 mask/continuity/coverage/threshold and endpoint policy, D-04 lean,
D-05 approved landmarks, D-06 selection/routes, D-07 schema and D-08 auth/assignment/
denial/revision/deletion. Private configs/shapes remain proposals. P1 still lacks
actual server identity/session/replay/review persistence; P3 producers/projection/
quality/fuzzy remain unintegrated. Review GET/POST, atomic revision/idempotency,
restart/deletion and A1–A8 evidence status remain as listed in QA/handoff.

Stop after Phase 10.1: no production integration, final release, optional 3D or next
phase. No teammate approval, external message, remote CI pass or personal student
verification is implied. AI assistance is recorded; Loh Su Ting must personally
understand/verify/explain the work and confirm the lecturer's permitted-use policy.
