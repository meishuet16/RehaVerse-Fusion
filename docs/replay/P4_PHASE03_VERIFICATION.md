# P4 Phase 03 — original-time pause verification

12 December 2026, Asia/Kuala_Lumpur. Phase 03 only. Existing branch
`feat/p4-motionmirror-qa`, clean starting commit `0caf6c6`. Reused the existing
`angle_pause.py` detector rather than creating a second pause implementation.
Trace: P4-F03, P4-T01/T02, O4/A4; proposal Appendix B, v0.2 defaults §4.

## Scope and source authority

Original instruction/proposal and v0.2 remain authoritative; CONTRIBUTING, module
ownership and D-01/D-02/D-03/D-05/D-07 still apply. All additions are P4-only internal
code/tests and documentation. No P3 geometry, gate thresholds, fuzzy rules, shared
schema, migration, endpoint, frontend or external dataset changed. No actual gate
or reference authorization is fabricated. The production adapter still requires
affected-owner approval and real P1/P3 producers; this task does not implement it.

## Canonical output and versions

The internal `AnglePause.duration_ms` is now the sole stored summary duration;
`longest_ms` remains a compatibility property reading the same value, not a second
calculation. It is null when UNAVAILABLE, 0 only for sufficiently observed active
motion with no qualifying hold. `intervals` preserve original frame IDs, start/end
timestamps and computed duration. `longest_interval` returns the earliest of tied
longest intervals only for MEASURED output; it is None for partial diagnostics.
`reason_codes` exposes the unavailable reason as a tuple.

Algorithm version is **p4-internal-angle-pause-v2** because gap diagnostics and
canonical output semantics changed. Frozen PauseConfig carries **p4-internal-pause-config-v1**
and the complete actual values. Existing defaults remain 5 deg/s, 300 ms minimum
hold, 250 ms maximum adjacent gap, interior median progress 0.1–0.9. Previously
implicit motion sufficiency is now explicit: `min_active_fraction=0.1`,
`min_observed_samples=2`. Each active side needs observed angle excursion at least
10% of its supplied reference excursion. These are uncalibrated internal development
criteria, not P3's quality gate, a complete-repetition check or clinical thresholds.
Custom config values are preserved in the result; unsupported versions rejected.

## Original-time and gap behavior

Progress uses each side's first valid angle and externally supplied positive finite
reference excursion, then median across active sides. Every side's absolute adjacent
velocity must be ≤5 deg/s; endpoints must lie inclusively inside configured interior
bounds, with positive timestamp difference ≤250 ms and no missing/gap flag between.
No resampling, smoothing, nominal-FPS duration or DTW phase is used. Duration is end
minus start on original timestamps, no rounding before comparison. Exactly 300 ms
qualifies; exactly 250 ms is allowed. Initial/final rest and the reference-relative
top reversal are excluded by interior progress. No active movement is UNAVAILABLE.

A missing sample, explicit discontinuity or oversized timestamp gap breaks a hold.
Qualifying intervals wholly inside valid observed segments are retained as **partial
diagnostics**, but any such coverage failure still withholds the overall summary
duration. Partial candidates never become a complete measured pause, no-pause zero
or fuzzy input. Leading missing observations can supply a first-valid baseline for
diagnostics only; the overall result stays UNAVAILABLE. This conservative policy
does not settle D-03 capture-slot or production coverage decisions.

Malformed core inputs/configurations still raise deterministic validation errors.
The proposed internal track wrapper returns explicit unavailable reasons for
rejected/unknown external quality, mismatched reference metadata, invalid received
masks or invalid reference/config, without inferring a gate from the angles.

## Internal handoff (not approved public signature)

- Core: `app.replay.angle_pause.measure_angle_holds(samples, reference_excursions_deg, config)`.
- Candidate track wrapper: `app.replay.track_pause.measure_track_holds(attempt,
  reference, received_mask, quality_status=..., config=...)`.
- ReferenceExcursions explicitly carries active sides in LEFT/RIGHT order, supplied
  excursion vector, exercise, feature version and coordinate profile.
- `quality_status` is required; only supplied ASSESSABLE can reach the core. Unknown
  or UNASSESSABLE withholds all inference; tests verify the detector is not invoked.
- Mask indexing uses the already documented P4-internal **received position** policy,
  not a guessed P3 sparse-ID/expected-slot contract. Raw objects remain immutable.

P1/P3 must map these internal objects through a reviewed shared adapter before
using duration_ms in fuzzy feedback. No browser pause algorithm or public route.

## Prior annotations and actual synthetic evidence

Phase 01's fixed annotation constants remain in `backend/tests/replay/annotations.py`
and are imported before algorithm calls. The CLI also declares proposal Appendix B
annotation input before running the detector: ascending hold 500–2,000 ms, 1,500 ms;
reference hold 0. These are prior **synthetic source annotations**, not independent
human/real-camera ground truth. No thresholds were tuned on this case.

Run from backend: `python -m app.replay.pause_experiment`. Actual output with source
and fixture hashes is `evidence/P4_PHASE03_PAUSE_EXPERIMENT.json`:

| Case | Actual output |
|---|---|
| Reference | MEASURED 0 ms |
| Paused attempt | MEASURED 1,500 ms, original interval 500–2,000 ms |
| Signed / absolute error versus prior synthetic annotation | 0 / 0 ms |
| Simultaneous DTW cost | 0 degrees: alignment can hide a genuine timing hold |
| Synthetic 1,000–2,000 ms window | Passed for this fixture only; not final real-camera A4 |
| Smooth moving interior at 5 deg/s | Reports 600 ms hold — known false-hold ambiguity |
| Small oscillating jitter, 0.2-degree steps / 100 ms | Reports 400 ms hold |
| Larger oscillating jitter, 1-degree steps / 100 ms | Reports 0 ms hold — noise sensitivity |

These deliberately expose limitations, not calibrated accuracy. Slow movement can
resemble a hold, and noise can suppress one; no clinically meaningful claim follows.
Existing synthetic fixtures/generator and prior historical evidence were not edited.

## Checks and stop point

Targeted pytest: `tests/replay/test_phase03_pause.py`, `tests/test_replay_angles.py`,
`tests/test_replay_pause_boundaries.py` from backend: **51 passed**, 22 new cases.
Coverage includes equal-length tie, first-valid baseline, both sides, invalid/missing
reference, mask/gate failure, no-active/minimum sample coverage, gaps preserving
candidates, canonical duration/version, plus prior irregular clocks, top/endpoint
rest, velocity/jitter and 300/250 ms boundary tests. No algorithm result fabricated.
Two long CLI description strings initially failed E501; wrapped strings and reran
checks with existing configuration. Full checks in `evidence/P4_PHASE03_RECHECK.txt`.

Full observed result: **149 backend, 39 frontend, 9 cross-module and 9 ML scaffold
tests passed**; 2 opt-in live smoke tests skipped. Ruff check/format (82 Python
files), frontend lint/format/types/build, schema and fixture checks passed. Existing
environment: Python 3.13.14, Node 24.14.0, npm 11.9.0 on Windows. The first Ruff
native exit was enforced separately from the aggregate script. No actual camera
calibration, external gate or shared schema integration test is implied.

Phase 03 independent work is ready for owner review. Real P1/P3 adapter, approved
capture/mask rules, clinical calibration and independent permitted-camera A4 remain
blocked. No real participant collection, device experiment, browser screenshot or
next-phase integration was performed. Existing later-phase work preserved. No
push/merge or external message. Responsible P4 member must personally verify and
understand the AI-assisted work under actual lecturer policy before assessed use.
