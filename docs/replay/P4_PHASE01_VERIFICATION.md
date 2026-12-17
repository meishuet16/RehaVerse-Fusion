# P4 Phase 01 — input and fixture verification

12 December 2026, Asia/Kuala_Lumpur. This turn executes only the newly supplied
Phase 01 prompt. Starting branch `feat/p4-motionmirror-qa`, clean starting commit
`e1d2d3c`. Earlier queued-phase implementations are preserved, not removed or
expanded. No new DTW, pause detector, renderer, API or integration is implemented.

## Existing work reused and gaps closed

Reused `AngleSample`, `AngleTrack`, `validate_samples`, existing public synthetic
angle fixtures and earlier mapping/compatibility regressions. Requirements/source
authority remains the original instruction, submitted proposal and verified local
v0.2 package; module ownership, contribution rules and D-01–D-08 remain unchanged.
This implements the independent portion of P4-F01/P4-T01–T03 and supports future
A2/A4 tests; it does not establish complete A2/A4 acceptance.

Added stable `ReplayInputError.code` values while preserving ValueError compatibility;
bad timestamps/frame IDs, nonfinite angles, channel mismatches and incompatible
metadata now have explicit machine-readable internal reasons. Numeric overflow is
rejected rather than raising an unexpected OverflowError. Internal metadata is
validated; no shared Pydantic/JSON Schema/TypeScript type changed.

Added `mask_received_samples`: masks index **received position** and must have the
same length with boolean entries. The returned tuple preserves every original frame
ID/time and explicit continuity flag. Masked angles become None; source objects
remain unchanged. No imputation, sorting, fabricated sample or sparse-ID-as-offset
access occurs. This is an isolated P4 mask convention, not unilateral approval of
the P1/P3 producer adapter or expected-slot denominator (D-03).

Added frozen InputConfig/InputReadiness with `p4-internal-angle-input-v1`. Default
minimum observed count is two, a structural development setting, not a calibrated
tracking threshold. Status is AVAILABLE/UNAVAILABLE, never ASSESSABLE; reason codes
distinguish empty, insufficient and no observations. Count zero means observed
sample count zero, not a measured pause or clinical score. A missing observation
stays None. This layer does not replace P3's gate or judge continuity/coverage.

## Fixture inputs and prior annotations

P4-only helper: `backend/tests/replay/helpers.py`, reading existing files through
`Path(__file__)` rather than current working directory. No shared fixture copy or
generator edit. Explicitly synthetic bilateral test replication uses (LEFT,RIGHT);
the default one-channel synthetic input is explicitly labelled LEFT. No measured
bilateral motion, webcam landmarks or approved joint map is implied.

Prior annotations live separately in `backend/tests/replay/annotations.py`, imported
by fixture-only tests without importing DTW/pause code:

| Input fact from proposal Appendix B | Prior expected value |
|---|---|
| Reference sample count / duration | 61 / 2,000 ms |
| Paused sample count / duration | 106 / 3,500 ms |
| Ascending 45-degree hold | 500–2,000 ms; 1,500 ms |

Tests check file timestamps directly (including stored 33.333 ms precision) and
46 consecutive equal angle observations spanning 45 intervals. Annotations are
fixed before any detector call and not derived from algorithm outputs. They are
synthetic source annotations, not independent human/real-camera ground truth.
No algorithm accuracy or DTW cost is newly claimed by this Phase 01 check.

## Verification

Commands use the existing backend venv; no dependencies/configuration changed:

1. Ruff format/check on the touched input modules and `backend/tests/replay/`.
2. `python scripts/generate_synthetic_fixtures.py --check`: unchanged/current.
3. From backend: `python -m pytest tests/replay tests/test_replay_angles.py
   tests/test_replay_track.py tests/test_replay_sampling.py
   tests/test_replay_pause_boundaries.py -q`: **63 passed**, 17 new Phase 01 cases.
4. Full `scripts/test-all.ps1` with the first Ruff check separately enforced;
   actual raw results in `evidence/P4_PHASE01_RECHECK.txt`.

Full regression result: **113 backend, 39 frontend, 9 cross-module and 9 ML scaffold
tests passed**; 2 opt-in live smoke tests skipped. Python lint/format (77 files),
frontend lint/format/types/build, schema and shared fixture checks passed. Existing
environment: Python 3.13.14, Node 24.14.0, npm 11.9.0 on Windows. An initial E501
line-length check on the added metadata type guard was corrected using the existing
formatter before the complete rerun; no shared configuration was relaxed. No test
failure remains. Document-only edits follow these checks before the local commit.

No new camera/device, browser visual, approved-pose adapter, auth or real-data test
was performed. Existing later-phase tests are run for regression only. No source
or test imports private `_requirements/`; existing isolation/schema checks apply.

## Handoff and stop point

Input order is immutable samples, original capture-relative milliseconds and
explicit active-side vector order LEFT then RIGHT. `input_readiness` can handle
structurally valid all-missing input when expected channel count is known; malformed
input raises a coded error rather than becoming a default success. Later adapters
must map these internal objects to affected-owner-approved schemas.

D-01 reference/angle producer, D-03 mask/expected-slot policy, D-05 landmark fixtures,
and D-07 shared schema freeze remain external dependencies; no new approval claimed.
Phase 01's independent input/fixture requirements are ready. Existing subsequent
work is preserved as history; this request does not start a new Phase 02 run.
No push, merge, force-push or external message. Responsible student Loh Su Ting
must verify/understand the AI-assisted material under the actual course policy.
