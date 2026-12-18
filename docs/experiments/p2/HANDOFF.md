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

## P3 · B3 review requested · 18 December 2026

Christ, please confirm the proposed reconstruction, endpoints, valid-frame policy,
reference selection and feature definitions before freezing A3. Keep UIPRMD_M07_RULE_COMPARISON
separate from the conditional UIPRMD_M07_BINARY fallback.

### Reproduce locally

From ml with the research environment active, place the two original segmented ZIPs in
data/raw/uiprmd and the Es1 CG and GPP trees in data/raw/kimore.
See [source, version and archive hashes](DATA_ACCESS_AND_PROVENANCE.md) and [setup](REPRODUCTION.md).

```sh
python -m pip install -r requirements.txt
python -m datasets.kimore_source
python scripts/audit_m07.py
python scripts/audit_geometry.py --preview
```

Run audit_m07 only on first installation into a clean workspace. Geometry reads the
pinned archives directly and can be repeated. Keep data/m07-local.png private.
Position inclusion-v2 fingerprint is
`c1f2430e9ad45aec14633dbdea6ff06cbeea3efa3ab52c95ebd8023564b0d87a`.
Paired file SHA-256 is
`5d4940f07b489d982d9cc921def06f6fb3a65e9973321a9c7c32f1745d2aba47`.
Hash the concatenated binary SHA-256 digests of position basename, position bytes,
angle bytes in label, subject, episode order. Neither hash freezes a split.

### Coordinate contract for review

[Paper §3, Tables 2 and 4](https://www.mdpi.com/2306-5729/3/1/2) and Zenodo Animation.m
define the sources. Pair Kinect/Positions and Kinect/Angles by condition, subject and
episode, replacing positions with angles and preserving _inc. Each row has 22 triples.
Paper joint n maps to index n−1 in datasets.uiprmd.KINECT_JOINTS.
Zero-based conversion parents in order are
`[-1,0,1,2,3,4,2,6,7,8,2,10,11,12,0,14,15,16,0,18,19,20]`.
Use datasets.kinect_m07.author_positions on matching original frame × 66 arrays.
Waist translation is absolute. For every child add its rotated local offset to the
parent point. Animation.m reads XYZ degrees and forms Rz @ Ry @ Rx on column vectors.
Accumulate parent rotation times local rotation, restarting the basis at local chest
rotation for both collars (indices 6 and 10). The head conversion uses neck despite
the plotting edge to chest. Preserve raw arrays. Omit MATLAB display smoothing,
plot-axis permutation and playback delay. No mirroring or resampling.

The author frame is right-handed, +X screen right, +Y up, +Z toward viewer.
Room alignment, camera tilt and gravity calibration are unavailable. Use +Y as display
vertical only. The paper describes YXZ, so this implementation reproduces the author
conversion and cannot independently establish Brekel's export order. Authors flag
lower-body issues. Median upper-arm length 26.42 source units is implausible in the
paper's stated mm. No inferred conversion. Restrict review to scale-free upper-body angles.

### Proposed A3 configuration

* Group all 20 episodes per subject. ACTIVE_SIDE fixes s07 and s10 left, others right.
  All 100 correct and 100 suboptimal episodes showed greater excursion on that
  predefined side. The comparison is diagnostic only. Never select the larger arm.
* Timebase is nominal i/30 seconds from zero. No timestamps or frame-drop evidence.
  Use original finite frames with nonzero vectors. Reject invalid inputs in this audit.
* Shoulder → elbow uses upper-arm → forearm origins (left 7→8, right 11→12).
  Hand origin is distal to forearm. Use chest → waist (2→0) for torso-down.
  Compute the angle in degrees via clipped normalized dot product.
* Excursion = P95 − P05 of angle. Deficit = max(0, reference excursion − attempt excursion).
  Lean = P95 absolute tilt of waist → chest relative to +Y. Use linear percentiles.
  Exclude pause. Christ to confirm whether display vertical is adequate and review
  the paper/code discrepancy before any rule comparison.

No rule comparison, real fold file or split hash exists.
Do not use parser fixtures as a release. After verification, inventory and freeze raw m07
via REPRODUCTION.md. Share the permitted local uiprmd_m07_subject5fold_v2 manifest,
SHA-256 split_hash and dataset fingerprint through controlled storage, never via Git.
Folder and suffix agree on 0 correct and 1 suboptimal. No specific error type.
Use inclusion-v2 eligibility. The prep-v2 interpolation and feat-v2 summary schema serve ML.
Use original paired positions and angles for P3 geometry, not scaled CNN sequences.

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
