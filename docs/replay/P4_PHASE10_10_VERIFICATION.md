# Phase 10.10 — adapter correctness and experimental pause evaluation

13 December2026 · P4 Loh Su Ting · branch feat/p4-motionmirror-qa.
Start/review d8c4a2cb5f4d76175296a93be08e98638a3f601d. Fetch succeeded; origin/main
remains f56e7f2426b73181afad5a124392f0f4f3e98aea. No branch change or merge this phase.
Lecturer/proposal authority and requirementsv0.2 retained; no C0 approval found.
This report supersedes earlier readiness summaries where behavior/counts differ.

## Reproduced defects and fixes

Raw PreparedPair from normal61 frames could be reused with different landmarks at
identical IDs/timestamps. Fresh recomputation gives27deg deficit and340 raw DTW cost;
stale unbound inputs previously gave0/0/AVAILABLE. Regression first run9 failed.
One P4-owned orchestration now snapshots source inputs deeply, calls P3 once and
creates BoundPreparedPair. Deterministic canonical SHA256 covers BOTH original
PoseSequence contents/metadata, exercise, reference identity/revision/approval fact,
actual FeatureConfig including up vector and active sides, actual default quality
configuration and private adapter version. Separate digest covers prepared angles,
features, masks, quality/provenance and reasons. Consumption validates both digests.
Swaps, coordinate changes at same clocks, revision changes, same-version configuration
changes and modified quality masks reject SOURCE_BINDING_MISMATCH. Raw PreparedPair
rejects UNBOUND_PREPARED_PAIR. Use prepare_bound_pair or analyse_perception_pair;
old raw adaptation is deliberately unavailable, not a compatibility fallback.

This is a PRIVATE provenance invariant, not authenticated identity or a signed trust
token. A trusted internal caller constructs it; it must not accept client-provided
fingerprints as reference approval/authentication. Frozen wrapper detects mutable
nested content changes; it does not freeze P3's public types. Deep source snapshots
and matching checks avoid unnecessary second geometry calculation; spy regression
confirms one prepare_pair call for each of both supported exercise enums.
IntegratedReplay v2-bound-provisional retains digest, actual FeatureConfig and
reference binding for audit. All such shapes remain private/unapproved.

P3 pair rejection reasons and prefixed underlying quality reasons now propagate to
replay and shared PauseResult. Existing reference plus failed attempt yields
ATTEMPT_UNASSESSABLE, not MISSING_REFERENCE; reference rejection is distinguished.
Incompatible source/unsupported input reasons remain P3 facts, not a duplicated gate.
Unavailable pause stays null; actual P3 fuzzy/crisp remains unavailable for rejected
inputs. Missing vertical calibration withholds dependent priority (existing test).
Full internal intervals remain separate from shared scalar longest endpoints.

Changed production: backend/app/replay/perception_adapter.py, pause_candidate.py,
pause_candidate_experiment.py. Updated integration tests plus new binding/candidate
regressions. Frontend integratedEvidence.ts receives formatting only. No geometry,
fuzzy thresholds, shared schema/router/auth/migration, stack, 2D engine or3D changes.

## Pause investigation — default unchanged

Historical robustness JSON and angle_pause.py/track_pause.py defaults are unchanged.
Inspected seed41 noise0.2deg: baseline0ms vs annotated1500ms. Inspected slow continuous
motion: baseline6400ms vs expected0. These are debug regressions, not unseen data.
One independently versioned candidate uses500ms windows, ordinary least-squares
slope <=0.5deg/s, observed range <=1.2deg, reference-relative interior boundaries,
original edge coverage and min300ms reported intervals. No interpolation/filtering
of timestamps or missing data. Baseline validation withholds results on missing,
explicit gaps or large original gaps/insufficient movement. Resource bounds5000
samples and256 observations/window; invalid config is rejected. Config is an
engineering experiment, not production calibration or an approved default.

Config was fixed before viewing held-out-synthetic outputs; no tuning followed.
Development seeds5/41 are separated from held-out913/914/915, with0/.1/.2/.4deg noise
and25/50ms sampling. Additional rest, multiple holds, slow continuous motion,
missingness, insufficient movement and resource caps are retained. Every original
input/seed/expected duration/config/result/time is stored in PAUSE_COMPARISON.json.
A posthoc400ms hold diagnostic, chosen to probe the500ms window limit, is reported
separately; it is NOT claimed unseen. Candidate misses it (0), baseline recovers400.
Thus candidate improvement is limited and does not justify changing the default.

| Group | Algorithm | Cases | Measured | Unavailable | Coverage | False pauses | Missed pauses | MAE ms (available annotated cases) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| development | baseline | 10 | 10 | 0 | 1.000 | 1 | 6 | 1360.0 |
| development | candidate | 10 | 10 | 0 | 1.000 | 0 | 1 | 190.0 |
| debug-inspected | baseline | 2 | 2 | 0 | 1.000 | 0 | 1 | 750.0 |
| debug-inspected | candidate | 2 | 2 | 0 | 1.000 | 0 | 0 | 0.0 |
| held-out-synthetic | baseline | 18 | 15 | 3 | 0.833 | 1 | 8 | 950.0 |
| held-out-synthetic | candidate | 18 | 15 | 3 | 0.833 | 0 | 1 | 163.33333333333334 |
| posthoc-diagnostic | baseline | 1 | 1 | 0 | 1.000 | 0 | 0 | 0.0 |
| posthoc-diagnostic | candidate | 1 | 1 | 0 | 1.000 | 0 | 1 | 400.0 |

Unavailable cases do not become zero and are excluded from MAE, with coverage
reported separately. Timing is local CPU experiment time, not browser/camera latency
or clinical validity. Environment inventory and per-case time are retained. Window
work includes original validation. Do not compare timing maxima from different
input supports as a general speed claim. Both algorithms keep AppendixB61/106,
reference0, paused1500ms; unchanged DTW raw cost0. Small windows/short holds and
noise still limit this candidate. Production changes require P1/P3 calibration.

## Actual verification and limitations

Commands from backend: .venv/Scripts/python -m pytest tests/replay -q (152 passed
before one final short-hold case); .venv/Scripts/python -m pytest -q (352 passed
final); .venv/Scripts/python -m app.replay.pause_candidate_experiment (artifact).
Root: backend/.venv/Scripts/ruff check backend scripts tests ml, followed by
scripts/test-all.ps1 with temporary VITEST_MAX_WORKERS=2 restored afterwards.
Aggregate passed backend351 before final test, cross9/2live skips, ML140/1research
skip, schema/fixtures and frontend lint, then FAILED format. Final backend352 rerun
covers final code/tests. No all-green aggregate or remote CI pass is claimed.
An initial binding implementation failed JSON serialization of QualityResult;
fixed canonical Pydantic JSON conversion and preserved failure transcript. Bound
integration regressions19 passed before adding both-exercise tests; final suite
includes21 new regression cases overall compared with reviewed331 baseline.

Frontend separate npm test -- --maxWorkers=2:188 passed; npm run typecheck and
npm run build passed. Initial default npm test ran alongside aggregate ML checks:
184 passed/4 failed (Overview, app-shell first route, heavy P4 Phase07 interaction,
P2 explorer); these failures/timing remain recorded, no causal resource conclusion.
A subsequent solo default rerun and formatting recheck are reported in their own
transcripts. Format initially reported35 files:34 previous P2/P3 files plus one
P4 integratedEvidence formatting issue. P4 issue fixed, its2 evidence tests rerun;
shared/other-member files untouched. No timeout, assertion or test skip weakened.

## Integrated MotionMirror and Design readiness

Both exercise enum integration regressions pass with same bound actual P3/P4
algorithms, using labelled synthetic landmarks. This does not establish correct
real camera viewpoint for both exercises. D01–D08 still unapproved. P3 joint IDs
and WORLD_M geometry exist, but an approved world-to-display projection/edge/mirror
contract for actual MotionMirror is still absent. No production convention invented;
no synthetic history or fake provider wired. Existing2D harness/playback preserved.
P1 still has comment-only CurrentActorDep, infrastructure0001 and no registered
session/replay/review services; real auth/assignment/storage/transactions/restart/
linked deletion/A1/A7 cannot run. A4 remains synthetic, not independently verified
camera acceptance. P2/P3 own real A3/A5 evidence and formalA6/A8 gates.

Requirement-by-requirement status is P4_PHASE10_10_COVERAGE.csv. No actual group
acceptance is newly marked PASS. Earlier reports/screenshots/transcripts and old
PDF are historical; this report and current logs supersede outdated summary claims.
Before Design submission: owner review of private binding/DTO, timestamp/mask/
projection conventions and calibration, disclosure of noise/slow/short-hold limits,
actual P1 integration prerequisites and permitted independent annotation protocol.
No report submitted, teammate approval or external owner message claimed.
AI assistance recorded; Loh Su Ting must verify/explain work and confirm actual
lecturer policy. Stop after10.10; no push/merge-to-main/production integration or3D.

## Final recheck

Default solo run:187 passed/1 failed (see FRONTEND_DEFAULT_SOLO transcript for exact
case); initial4-failure run overlapped aggregate ML work, so no isolated root cause
is asserted. Format recheck after P4-only formatting correction:34 P2/P3 files still
fail; no P4 file remains in that warning list. No full-suite-green claim. Source
formatting-only change reran its2 evidence tests successfully. Final backend352
passed after last short-hold diagnostic test. Frontend188/two-workers, types/build
passed on unchanged frontend semantics. Full command transcripts remain unmodified.
Current implementation commits cfc9978,0f9ed39,8eed833; final docs/format commit follows
in git history. No push, merge, history rewrite or next-phase execution.
