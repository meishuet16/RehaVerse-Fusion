> Current update: Phase10.10 (13 December2026), see [verification](P4_PHASE10_10_VERIFICATION.md) and [individual coverage](P4_PHASE10_10_COVERAGE.csv). Earlier counts, adapter v1 behavior and reports below are historical; bound adapter v2 rejects raw PreparedPair. Default pause remains unchanged. No real acceptance or production readiness implied.

# P4 continued development audit — 13 December 2026

Branch feat/p4-motionmirror-qa. Start a102734; reviewed main f56e7f2426b73181afad5a124392f0f4f3e98aea.
Main fetched and merged with ort, no conflicts, commit0276f6b; P4 commits preserved.
No merge into main, rebase, force push or push. New P3 prepare_pair/angle_series/
quality/features/priorities and P2 ML/research modules are real implementations.
P1 auth dependency remains comment-only; no sessions/replay/review router/domain
migrations. Public DTOs remain drafts. Local manifest v0.2 verified; main's
REQUIREMENTS_PACKAGE.md still describes oldv0.1 receipt, retained for P1 coordination.
No implied request to publish ignored source requirements; previous upload issue
remains separate from this development task.

## Actual independent integration
c859fc4 introduces P4-private perception_adapter using actual prepare_pair output,
explicit bilateral order and positional quality masks. Reference approval/exercise
binding are caller-supplied P1 facts, never inferred. Shared non-decreasing timestamps
are stricter in P4: duplicates explicitly reject. P3 sparse frame schedule may reject
sparse IDs; original IDs are preserved, not renumbered to manufacture passing quality.
Full internal pause intervals retained; shared PauseResult stores longest endpoints
only. Null stays unavailable; actual PreparedPair.priorities supplies fuzzy/crisp and
fired rule IDs/strengths/antecedents/config. No P3 code/thresholds modified.
Actual synthetic landmarks61/106 through P3 extraction and P4:0/1500ms pause,
LOW/MEDIUM fuzzy, zero DTW within floating tolerance. Reference excursion81deg,
paused observed74.25deg, deficit6.75deg despite identical geometry/path shape:
P95/P05 is sample-distribution sensitive to repeated holds. Evidence for P3 review,
not an algorithm fix or clinical observation. Artifact contains full inputs/configs.
69b311f maps executed spatial/pause/fuzzy evidence into existing EvidencePanel;
2 real-artifact frontend tests passed. Source refs remain unresolved proposed IDs.
No production fake provider. 10.5 frame projection/wiring remains blocked on approved
P1/P3 joint/display contract. Existing 2D engine/harness preserved.

## Robustness and limitations
cfe51d2: python -m app.replay.robustness_experiment, seed41,12 synthetic stress cases;
existing defaults frozen, no tuning on evaluation cases. Exact-time baseline compares
only matching original timestamps (reported support), never interpolation/nearest fill.
No accuracy superiority inferred from unequal support. Runtime includes tracemalloc;
Python peak excludes native/OS memory. Actual platform/processor/Python in JSON.
Known hold1500ms and two holds longest600ms recovered; initial/final rests0ms;
noise0.2deg seed41 missed known hold (1500ms absolute error). Slow continuous motion
falsely measured6400ms pause. Missing/invalid reference/caps unavailable. Speed-scaled
same-shape inputs retain zero DTW. All actual metrics and negative cases retained.
Calibration remains separate: engineering defaults unchanged; these are synthetic
stress cases, not held-out human acceptance or clinical calibration.

## Verification and failure provenance
First aggregate baseline: backend320,cross9 pass/2live skips; ML14 collection errors
because NumPy absent. Installed ONLY main-pinned ml/requirements-ci.txt in existing
venv; no dependency files changed. Subsequent aggregate: backend328,cross9,
ML140 pass/1skip (full research/PyTorch absent), then frontend format FAILED on34
new P2/P3 files. No blanket formatting or teammate edits. Main format issue recorded
for owner review; aggregate is NOT green. Initial integration test failures were
frozen fixture mutation mistakes corrected with model_copy, then duplicate timestamp
and sparse slot assumptions were corrected by explicit rejection/preserving P3 gate.
Final backend330 before robustness extra test; targeted replay131 plus robustness1
passed. Frontend two-worker baseline186 passed and build/typecheck passed, before
2 new evidence tests. Final rerun transcripts carry final totals. Default frontend
reported separately; remote CI not queried. Ruff passed independently.

## Acceptance, handoff and remaining Design work
P4_ACCEPTANCE_RUNS.csv is reusable NOT_RUN/BLOCKED evidence matrix, including10 A1
runs, A2 faults, A4 independent annotation, A7 auth/persistence/deletion and A3/A5
owner evidence plus A6/A8 gates. Fill actual/evidence/commit/environment after real
runs; never convert test doubles to acceptance PASS. Usability/keyboard and P4
synthetic playback tests remain historical evidence; no new user study/camera run.
P4_RENDERER_HANDOFF.md documents existing rendering-only boundary for optional P1
3D; no architecture refactor or avatar work justified. 10.8 production is blocked
on P1 actor/assignment, domain schema/transactions/idempotency/retrieval/deletion.
A1,A7 blocked; A2 partial; A4 synthetic only; A3,A5 real data blocked; A6,A8 formal
gates pending (P2 interim Watch NO_GO). No clinical/model-performance claims.

F01 provisional actual producer adapter tested; F02/F03 internal algorithms tested;
F04–F06 existing isolated2D/time/controls tested, approved landmark projection pending;
F07 actual supplied evidence adapter tested, session integration pending; F08–F10
actual auth/persistence blocked, pure/UI portions available; F11 internal faults
regressed; F12 optionalP1 ownership, not P4 implementation.
T01 synthetic PASS; T02 partial (independent real annotation pending); T03 internal
PASS; T04 isolated PASS; T05 blocked; T06 partial; T07 blocked real persistence;
T08 partial planner/UI only; T09 blocked; T10 internal PASS; T11 partial keyboard/UI,
not new target-camera latency. Detailed A1–A8 matrix never marks incomplete runs pass.
Before21Dec: resolve C0 schemas/masks/timestamps/projection/calibration, P1 service
availability and review, supply approved shared fixture protocol, incorporate negative
pause/percentile findings in group Design; confirm gates and authorised dataset access.
No external message/team approval/submission claimed. AI assistance disclosed; Loh
Su Ting must verify/explain all contributions and confirm lecturer policy.

## Final independently executed checks and commands

Final backend `.venv/Scripts/python -m pytest -q`:331 passed. Frontend
`npm test -- --maxWorkers=2`:188 passed; default `npm test`:187 passed/1 Overview
first-load failure. `npm run typecheck` and `npm run build` passed. Python Ruff check
and format154 files passed; schema/fixtures checks passed in aggregate. Cross9 pass,
2live skips; ML140 pass,1full-research skip. Frontend lint passed before aggregate
format stage; 34 P2/P3 format issues remain external-owner blocker, not green suite.
No app shell, shared schemas/router/migrations/P1/P3 code edited by P4.
Requirements local manifest0.2 hashes verified; no runtime/test import from it.

Phase10.5 safe portion: `integratedEvidence` consumes actual executed P3 values,
nullable measurements and actual fired rules; no geometry/fuzzy recomputation.
Trusted decoded presentation props only, not public JSON decoder; same source
identity must be supplied by future approved P1 adapter. Reference IDs/projection
and production joint mapping remain unapproved. Actual raw landmarks/config and
full internal/shared results are in P4_PHASE10_4_INTEGRATED.json.
Final commits0276f6b,c859fc4,cfe51d2,69b311f plus final docs/evidence commit.
Source tests were run before feature commits; final reruns include all new tests.

## Reusable acceptance procedure and checklists

For each CSV row fill actual input provenance, approved prerequisites and environment,
execute expected scenario, retain transcript/screenshots/DB assertions, then record
actual output, PASS/FAIL/BLOCKED, evidence and exact tested commit. Never infer full
acceptance from pure planners or synthetic inputs. No blank denominator becomes zero.
Usability: keyboard-only tabs/control labels; focus/denial transitions; pause marker
comprehension; desktop/mobile overflow; screen reader names; no clinical wording.
Performance: rerun seeded stress CLI on declared hardware, retain per-case support,
path/cost/error/unavailability, Python peak and tracing overhead; do not tune held-out
cases. Regression: run P4/perception/backend/frontend suites, quality rejects, source
revision binding, absent data, caps, stale/abort/retry, both replay clocks and2D renderer.
Release checklist: owner-approved C0 and migrations/auth, A1 ten runs, A2 faults,
independentA4, actualA7, realA3/A5 evidence, formalA6/A8 decisions, reproducible setup,
reviewed PR/teammate approval, honest limitations and AI disclosures. All unmet items
stay pending. No release tag or claim in this work.
