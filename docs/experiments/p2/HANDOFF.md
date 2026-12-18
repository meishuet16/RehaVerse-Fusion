# P2 integration handoff · issue #1

These are proposed integration steps. No owner acceptance or approval has been recorded.

## P1 · API and shell

Keep /research as registered in navigation.ts and AppRoutes.tsx. Confirm that choice at
contract freeze. /benchmark is the API namespace and an alternative page suggestion.
P1 adds the following to backend/app/api/router.py alongside the existing routers.

```python
from app.benchmark import router as benchmark

api_router.include_router(benchmark.router)
```

Then replace the temporary central-404 assertion in the P2 benchmark security test with
a successful empty-list check in coordination with P2. Use existing pinned dependencies,
no ML import, training trigger or migration. Agree evaluator access before any protected release.

| GET under /api/v1 | Expected after registration |
|---|---|
| /benchmark/runs | 200 with data array and request_id. Current authorised list is empty. |
| /benchmark/runs/unknown/logreg | 404 NOT_FOUND with request_id |
| /benchmark/runs/{run_id} | 200 with data containing the matching BenchmarkRun only |
| Either endpoint with invalid registry or inconsistent populations | 503 BENCHMARK_EVIDENCE_UNAVAILABLE |

The real app currently returns 404 until mounted. Research Lab distinguishes unavailable,
loading, network failure, invalid evidence, ready-empty and verified runs. Excluded records
produce no charts. Review the [reader and examples](../../../backend/app/benchmark/README.md).
The unchanged aggregate contract carries task, dataset and version, split ID, run ID,
model, commit, seed, metrics, coverage sentence, status, relative evidence reference and limitations.
CI suffixes are _ci_lower and _ci_upper. confusion_ij counts actual i predicted j.
No raw participant data, unrestricted notes or local paths. The review-controlled allowlist
and grant registry remain the trust boundary. The digest detects mismatches, not authorship.

Proposed change pending P1 and affected owners: an optional aggregate detail resource for
run date, model version, validated hyperparameters, hardware, training duration and
per-epoch aggregate validation curves. P2 produces and Research Lab consumes it.
No dates inferred from folder names and no curves inferred from final metrics.

## P3 · A3 dependency BLOCKED

Use UIPRMD_M07_RULE_COMPARISON, distinct from UIPRMD_M07_BINARY. See DATA_SHEET.md.
B2 verified the [Zenodo v1.0 source and hashes](DATA_ACCESS_AND_PROVENANCE.md).
Follow [B2 setup](REPRODUCTION.md) from ml and run `python scripts/audit_m07.py`.
The protected raw/uiprmd/zenodo-23104965-v1.0 tree contains 200 segmented episodes,
100 per condition. Verify the [fingerprint and inclusion rules](DATA_SHEET.md).
The 22 triplets follow KINECT_JOINTS in ml/datasets/uiprmd.py. Group by subject
across both conditions. Timing is nominal 30 Hz. Units are mm. Waist is absolute,
the other 21 joints parent-relative. Christ must confirm component orientation,
vertical, reconstruction and active side before geometry or threshold work.
No rule comparison, real fold file or split hash exists.
Do not use parser fixtures as a release. After verification, inventory and freeze raw m07
via REPRODUCTION.md. Share the permitted local uiprmd_m07_subject5fold_v2 manifest,
SHA-256 split_hash and dataset fingerprint through controlled storage, never via Git.
Folder and suffix agree on 0 correct and 1 suboptimal. No specific error type.
Use inclusion-v2 eligibility. The prep-v2 interpolation and feat-v2 summary schema serve ML.
Use original raw positions for P3 geometry, not scaled CNN sequences.

Both methods need the same training-subject representative correct repetition, raw positions,
arm range and absolute lean definitions, eligible outer folds and tuning budget. Select thresholds
and reference only on training participants, freeze before testing. Pause excluded. Medium
or high is flagged. Return aggregate task, version, fingerprint, split hash, method/config IDs,
commit, seed, availability, exclusions, attempted and assessed counts, false flags / correct,
misses / suboptimal by fold and overall. Unavailable denominators stay null.
P3 interprets the comparison. See GATES.md for pilot and Watch coordination.

## P4 · demo and QA

Show the two study tabs and explain why access is pending. Demonstrate empty or unavailable
states honestly. Never display fixture outcomes as real performance. No permitted real
comparison, failure example or chart-ready values exist. Future reviewed folders contain
metrics.csv (metric, value, n_boot, seed), manifest.json and evidence.json. Join by run ID,
version and split, compare identical eligible populations only. Cite the matching commit and
discuss a permitted failure with its denominator. Reproduce using REPRODUCTION.md.
The synthetic omission and negative-result tests are engineering examples only.

## Phase A checkpoint · 17 December 2026

At 4981e06 the central GET still returns structured 404. The independent router tests
cover empty, permitted SYNTHETIC fixtures, unknown IDs, unavailable evidence and read-only
access. When a binary confusion matrix exists, P2 now checks pooled Macro-F1 and any
reported class recall against its counts. Contradictory runs are excluded individually.
An unreadable registry or inconsistent comparison population makes the service unavailable.

Shared v1.0 is the team baseline. Individual sign-offs were not supplied. CAMERA,
SYNTHETIC and APPROVED_RECORDING remain distinct. Camera origin confers no release permission.
P1 still owns registration, identity, session access and persistence. P3 supplies mapping
and calibration. P4's router factory alone cannot establish production availability.
See the [current handoff](../../replay/P4_P1_P3_INTEGRATION_HANDOFF.md) and
[P2 design draft](PROJECT_DESIGN_CONTRIBUTION.md). No shared changes are needed here.


## Phase B2 current checkpoint · 18 December 2026

The latest `main` is `14425ae9a1c3090d2f837676d5a7d2fd9ec9b1e9` (PR #15 merged; latest CI run #45 passed). P2's official UI-PRMD v1.0 acquisition and structural audit are merged. The KIMORE snapshot is also inventoried. Do not repeat acquisition or rebuild the ML pipeline.

**P2 status now**
- UI-PRMD raw m07: source acquisition, checksum/CRC and 200-file structural audit complete. P3 geometry confirmation and a real subject-fold manifest are still pending.
- KIMORE: local source snapshot inventoried; cTS recording/trial linkage, repeated-recording resolution, timing semantics and applicable clinical-data use terms remain unresolved. Keep KIMORE as primary until evidence establishes it is unusable.
- A5: no real folds, training, held-out predictions or real metrics. Keep BLOCKED; synthetic runs remain software checks only.
- Research Lab: frontend and P2 benchmark router exist, but `backend/app/api/router.py` on main still does not include `app.benchmark.router`. P1 owns this change. P1 PR #17 currently adds backend-backed sign-in/session client; its changed-file list does not include the central API router registration.
- P4: PR #41 is open and Draft, awaiting P1/P3 review and production acceptance. Do not assume the final replay/review flow is released.
- The P2 Project Design contribution has been refreshed in the shared Design Report on 18 December. The Design submission remains due 21 December; final Prototype/Report/Presentation remain due 21 January.

**Next actions by owner**
1. P2 + P3: confirm m07 coordinate interpretation, then agree eligibility and freeze/share the subject-grouped split manifest and split hash through controlled storage (never Git).
2. P2 + lecturer/team: resolve KIMORE clinical-sheet/derived-use terms and whether Exercise 1 cTS is recording-level; document any approved scope decision.
3. P1: mount the P2 benchmark router and confirm the central empty/unavailable/unknown-run API responses.
4. P2: after geometry/data gates, run only the approved real A5 task; otherwise preserve the blocker and explain it honestly in the final report.
5. P2 + P4: supply only reviewed, permitted aggregate results and limitations for Research Lab/demo/report.
