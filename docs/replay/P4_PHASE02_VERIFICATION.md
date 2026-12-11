# P4 Phase 02 — DTW core verification and handoff

12 December 2026, Asia/Kuala_Lumpur. Phase 02 only. Branch
`feat/p4-motionmirror-qa`, clean starting commit `f3ce409`. Reuses existing Phase 01
inputs and earlier DTW implementation; no duplicate DTW module, no pause/UI change.
Source trace: P4-F02, P4-T01/T03, O4/A4; original proposal Appendix B and v0.2
default mean absolute side-angle distance. This is internal engineering work, not
approved shared schema, P3 geometry or clinical assessment.

## Existing implementation verified

`app.replay.angle_dtw.align_angles(reference, attempt, config)` computes exact DTW
over supplied observed angle points; no sampling in that core call. Local distance
is mean absolute degree difference across explicit side channels. Recurrence:
`D[i,j]=d(i,j)+min(D[i-1,j-1],D[i-1,j],D[i,j-1])`; origin 0, remaining initial
border infinity. Deterministic tie order diagonal, vertical, horizontal. Backtrack
and reverse original frame-ID pairs. Normalized cost is raw cost / path length,
not probability, recovery, correctness or quality percentage.

The tiny hand-computed test uses local distance rows `[0,5,10]`, `[10,5,0]`,
cumulative rows `[0,5,15]`, `[10,5,5]`: raw cost 5, path length 3, normalized 5/3.
It independently asserts the asymmetric path `(10,20),(10,40),(90,99)` rather than
reimplementing the recurrence as the expected-value oracle. Existing multichannel,
deterministic tie and malformed-input cases are retained.

## Configuration, bounds and source mapping

Added frozen `DtwConfig` carried in every internal AngleAlignment result:

- `max_selected_samples=300`, configurable downward, hard bound 2–300;
- `max_source_samples=10000`, configurable downward, hard bound 1–10,000;
- `missing_policy='reject'` by default; optional explicit `'exclude'`;
- `config_version='p4-internal-dtw-config-v1'` alongside the unchanged recurrence
  algorithm version `p4-internal-angle-dtw-v1`.

`app.replay.track_alignment.align_tracks(reference, attempt, config)` checks exercise,
side order, coordinate profile and feature versions, source bound and sufficient
usable points, then timestamp-selects at most the configured cap before allocation.
Nearest original timestamp to uniform targets is selected, earlier on a tie;
duplicate selections are deduplicated. Usable endpoints survive; no interpolated
angles, synthetic gap frames or stretched timestamps. A long track may yield fewer
than the cap due to duplicate target selections. Track-level alignment requires two
usable points; the numerical core permits the mathematically defined one-point case.

Selection uses O(k log n) lookup plus O(n) preparation; DP time/memory O(k*m), at
most 90,000 cells. Exact Appendix B uses all 61/106 samples without resampling or
a band constraint, within the same safe allocation bound. No heavier dependency.

## Explicit unusable-sample option

The old strict behavior remains the default. Under opt-in `missing_policy='exclude'`,
None angle observations are removed **only from DTW's numeric input**. The source
track, timestamps, frame IDs and flags remain immutable. Result carries original
`excluded_reference_ids`/`excluded_attempt_ids` and gap-before IDs for each source.
Leading/trailing missing samples are recorded; endpoints refer to first/last usable
observations, not fabricated original endpoints. Gap metadata uses original source
IDs even when the following sample is not selected by timestamp capping.

The path pairs observations across phases, never claims continuous observed motion
through gaps. No pose or pause is inferred. Replay consumers must preserve missing
regions using source/gap metadata; converting this to shared result/payload schemas
remains D-02/D-03/D-07 owner work. Exclusion does not override a failed P3 quality
gate or authorise an endpoint. A production rejected/insufficient adapter response
is still BLOCKED pending the actual gate and approved shared contract.

## Tests, reproducible command and evidence

New Phase 02 tests cover exact self/paused sequences, 46 many-to-one mappings at
ascending 45°, matrix arithmetic, finite/nonnegative/normalized costs, timestamp
selection coverage and allowed DP steps in selected-position space, sparse IDs,
explicit missing/gap metadata, leading/trailing missing input, deduplication,
insufficient/all-invalid data, config limits and metadata incompatibility. Existing
Phase 01 invalid-time/nonfinite/channel tests run as regression; originals unchanged.

Run from backend: `python -m app.replay.dtw_experiment --repeats 5`.
This DTW-only CLI reads existing labelled fixtures, prints actual path/cost/config
and five measured local elapsed times. No pause module import or inference. Actual
JSON is in `evidence/P4_PHASE02_DTW_EXPERIMENT.json`; fixture/source hashes and
environment are recorded there. Timings include input checks/selection and are
machine/process-specific, not capture or end-to-end latency and not a pass target.

Targeted tests: `python -m pytest tests/replay tests/test_replay_angles.py
tests/test_replay_track.py tests/test_replay_sampling.py
tests/test_replay_pause_boundaries.py -q` from backend. Full checks use
`scripts/test-all.ps1`, with first Ruff native command enforced separately.
Raw final results: `evidence/P4_PHASE02_RECHECK.txt`. Initial lint found a cross-module
default-constructor B008; replaced it with an immutable module-level default, not
a lint/config exemption. A long timing-description string also triggered E501;
wrapped the string and reran the checks without weakening configuration.

Actual results: **77 targeted replay tests**, including 14 new DTW cases;
**127 backend, 39 frontend, 9 cross-module and 9 ML scaffold tests passed** in the
full run; 2 opt-in live smoke tests skipped. Ruff/format (79 Python files), frontend
lint/format/types/build, schema and fixture checks passed. Environment: Python
3.13.14, Node 24.14.0, npm 11.9.0 on Windows. Fixture path length 106, self and paused
raw/normalized costs all 0. Measured local elapsed ms: 8.5977, 8.7620, 8.3086,
8.7400, 8.7321 (median 8.7321). These are observations of this process, not portable
performance promises. Source hashes capture the actual working bytes at execution.

No shared fixtures, generator, router, auth, database, Pydantic/TS schema, geometry,
frontend or pause code changed. No camera/landmark/clinical experiment or new
approved-source adapter is claimed. No new screenshot or real-time benchmark.

## Next-phase readiness and stop

Internal DTW is ready for the existing next-phase algorithms and later reviewed
P1/P3 adapter. Callables/result configs above are proposals, not frozen wire types.
D-01/D-02/D-03/D-05/D-07 still block production coupling. Human verification and
course AI-policy confirmation remain Loh Su Ting's responsibility. This task stops
after Phase 02; later-phase work already on the branch is preserved, not advanced.
No push, merge or external message.
