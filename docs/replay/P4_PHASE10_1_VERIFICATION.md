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
