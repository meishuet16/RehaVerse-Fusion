# P4 Phase 11B remediation and integration handoff

Status **INTEGRATION_PENDING**. The review remediation is on
`feat/p4-production-integration` and [PR #12](https://github.com/meishuet16/RehaVerse-Fusion/pull/12).
The experimental work is on `feat/p4-gap-aware-pause`, based on the remediation.
No merge into main or production activation is included.

## 11B-1.1–1.3 — review remediation

Main at `1f5452c` included PR #10. Merge `c00bffc` preserved the P1 Capture
steps, exercise previews, reference selection and the same CameraStage across
Camera and Record. The P4 replay action is rendered after RecordControl and
remains disabled until a real saved ID is supplied. Sidebar and routing remain
unchanged. No completed capture/save flow currently supplies that ID.

Commit `0f84369` moved AJV to development dependencies, added the validator
freshness CI check and preserved HTTP error details when request IDs are absent.
The header is the fallback and missing IDs become null. Success envelope
validation remains strict for shared-v1 consumers. The unreachable replay fallback
was removed. Lockfile root metadata now matches package.json, including name,
version and engines. The generated validator imports without a runtime require.
Browser fixtures and Capture/API regression tests were updated.

Files include Capture and replay pages, shared API client, package manifests,
CI, API/Capture tests and the isolated browser harness. The other Capture files
came from main. PR #12 was mergeable after the push and its description and
review follow-up were updated. Re-review was requested from jiahui-1101 and
meishuet16. Required approval remains pending.

Verification from the remediation branch

- `npm test -- --maxWorkers=2` in frontend — 295 passed, 33 files.
- Frontend lint, typecheck, build and validator freshness passed.
- Targeted Prettier passed. Full frontend Prettier reported 66 files, including
  existing P1/P2 formatting. Unrelated files were left unchanged.
- Backend pytest — 423 passed. Root tests — 34 passed, 12 skipped.
- Ruff check and format, schema export, synthetic fixture and P4 producer
  freshness passed.
- Edge navigation harness passed with isolated HTTP doubles. An initial run
  failed because the harness did not intercept exercises or follow the new
  Capture steps. The harness was updated and passed on rerun.
- Build warns about the large ModelViewer chunk.

## 11B-2.1 — saved replay

PR #16 remains open at `5e04264` and is approved for the scoped backend
foundation. Its real replay route is gated by `REHAVERSE_FEATURE_SAVED_REPLAY`.
The current branch still lacks that P1 router and configuration. The existing
Phase 08 guard therefore remains valid here. After #16 merges, replace the
unconditional guard with flag-off and flag-on tests against the real application,
then exercise owner, assigned supervisor, denied, incomplete, deleted and
binding cases over HTTP and the database. Verify provenance and the approved
display projection before enabling production replay. P1 must verify consent
and source provenance on the server. A client CAMERA label is insufficient.

## 11B-2.2 — experimental gap policy

The separate candidate requires an explicit expected-slot ID list, retains
original timestamps and observations, and records estimates separately. Sparse
IDs cannot establish missing slots. Absent slots without timestamps and
leading or trailing gaps are never reconstructed. Coverage must reach 80%;
each reconstructed run must be shorter than 5% of expected slots. Nearby
observations must support a constant or timestamp-weighted linear estimate.
Unresolved gaps yield partial diagnostic holds or unavailable results.
Estimated intervals remain labelled estimated. No production caller selects
this candidate and the shared v1 schema is unchanged.

Run from backend with `python -m app.replay.pause_gap_experiment --output PATH`.
The [synthetic evidence](evidence/P4_PHASE11B2_GAP_EXPERIMENT.json) includes
both exercises, separate development/evaluation cases and the strict and window
baselines. Thresholds are exploratory. The evaluation has 30 cases per method.

| Method | Results available | False pauses | Missed pauses | Duration MAE (ms) |
|---|---:|---:|---:|---:|
| Strict | 6/30 | 2 | 2 | 7826.7 |
| Window | 6/30 | 0 | 0 | 14.8 |
| Gap 100 ms | 18/30 | 4 | 4 | 2820.0 |
| Gap 150 ms | 18/30 | 4 | 4 | 2820.0 |
| Gap 200 ms | 22/30 | 4 | 4 | 2309.1 |

MAE uses available results only, so the methods have different denominators.
The long slow-motion case dominates the strict and gap errors. Hidden movement
with equal endpoints produces false estimated holds in both exercises. The
200 ms setting increases coverage and also accepts longer gaps. Localization
and estimated-sample fractions are recorded per case and in the evidence summary.
These fixtures cannot establish camera accuracy or clinical validity.

Recommendation: retain the strict production default. Do not promote any
candidate. P1/P3/P4 must agree on expected-slot provenance, estimated/partial
semantics and uncertainty, then evaluate on independently annotated approved data.
The 100 ms option is the most conservative of the tested thresholds.

## 11B-2.3 — quality, completeness and cadence

P3's quality gate uses nominal 30 FPS to infer missing slots from timestamp
deltas and frame-index deltas, with an 80% usable threshold and 250 ms maximum
unobserved gap. Its valid mask is indexed by received position. P1's #16
orchestrator currently passes `reference.capture_fps` to both pose sequences.
The shared v1 sequence does not carry independent attempt FPS. Actual original
timestamps remain the P4 duration timebase. P1/P3 should confirm how independent
attempt capture metadata and cadence verification will be supplied.

The #16 lifecycle saves only ANALYSED sessions. It persists an explicitly
incomplete analysis snapshot but does not permit marking it SAVED. P1 must
decide whether a separately labelled incomplete history entry is appropriate.
P3 must retain unavailable priority when required measurements are missing.
No fuzzy rules, lifecycle or shared contract were changed.

## 11B-2.4 — review integration

The P1 #16 branch contains the SQLite migrations, server identity resolution,
assignment checks, IMMEDIATE transactions and append-only review tables. It
remains unmerged. P4's router is a factory and requires the real
`ReviewBackend` adapter. After #16 merges, reconcile its stored review rows
with P4's service protocol, reuse P1's transaction and authorization helpers,
and register the router with P1. Verify revision/idempotency, audit linkage,
restart and linked deletion over real HTTP and storage. P1 owns central routing
and migrations. No duplicate database or authentication was introduced.

## 11B-3 and Phase 12 — acceptance and report

Full acceptance remains blocked on #16 and #17, real server-verified provenance,
the approved display projection and joint mapping, review registration and
the actual capture/save workflow. After those land, run the live opt-in
workflow and negative access, persistence/restart/deletion, browser, camera,
independent pause annotation and target-laptop checks. Use synthetic input for
initial service tests. Human collection requires the approved adult protocol.

For the Design and Final Reports, use the existing P4 design contribution,
verification records and historical experiments. The gap experiment adds
synthetic evidence only. Show the standalone MotionMirror route, shared
ReplayWorkspace, and the unavailable state in the demonstration until production
integration is verified. Preserve the contribution and AI-use records.
