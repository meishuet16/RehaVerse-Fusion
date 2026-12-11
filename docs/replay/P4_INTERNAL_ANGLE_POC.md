# P4 independent angle PoC

12 December 2026. Follow-up authorization: proceed with independent work and leave
external dependencies pending. Branch `feat/p4-motionmirror-qa`, Phase 00 audit
commit `44d278b`, foundation `411c608`. The Phase 00 handoff remains a historical
snapshot; this follow-up advances only the internally scoped synthetic PoC.

## Implemented

- Immutable, internal AngleSample carrying original frame ID, timestamp, angle
  channels and explicit continuity flag. This is not a proposed shared wire schema.
- Bounded DTW: mean absolute per-channel degree distance, deterministic diagonal /
  vertical / horizontal tie order, original-ID path, raw and mean-path costs. At
  most 300 samples each (90,000 cells); oversized inputs are rejected, not silently
  resampled. Missing angles and explicit gaps are rejected pending shared policy.
- Experimental original-time hold measurement using supplied per-side angles and
  reference excursions, not landmarks. v0.2 seeds: 5 deg/s maximum velocity per side,
  300 ms minimum hold, 250 ms maximum observed gap, median progress 0.1–0.9. It
  returns every qualifying interval and longest duration, using actual timestamps.
- Conservative internal pause coverage policy: any missing sample, explicit gap or
  oversized time gap withholds the result. Complete inactivity is unavailable;
  zero means observed active movement with no qualifying interior hold. Invalid
  configuration, nonfinite values and non-increasing times raise ValueError.

No nominal-FPS duration estimate, gap interpolation, landmark geometry, shared
quality gate, public endpoint, database or UI change is included. DTW intentionally
ignores speed in its distance; timestamps remain unchanged in inputs. Callers must
truthfully supply continuity: sparse IDs alone do not prove a dropped capture slot.

## Synthetic verification

Existing shared fixture inputs are reused without changing the generator or files.
For 61 reference / 106 paused samples, DTW raw and normalized cost are 0; the
reference has no qualifying hold and paused original interval is 500–2000 ms,
duration 1,500 ms. This is a synthetic logic result, not webcam accuracy or complete
A4 validation. Independent real/approved annotation and coverage evaluation remain
future work. No clinical correctness, safety, recovery or quality score is produced.

Tests cover the proposal fixture, original IDs/path monotonicity, known nonzero
multichannel cost, deterministic ties, empty/missing/nonfinite/oversized inputs,
time ties, irregular timestamps, explicit gaps, endpoint rest, inactivity, multiple
holds, bilateral velocity, small jitter, minimum duration and bad configuration.
Full existing checks and raw output are recorded in `evidence/P4_01_CHECKS.txt`.

Observed verification: 55 backend tests passed (34 existing + 21 new), 9 cross-module
and 9 ML scaffold tests passed; 21 frontend tests passed. Two opt-in live smoke
tests were skipped in this run; the previous Phase 00 live result is historical,
not a rerun claim. Ruff check/format, frontend lint/format/types, schema/fixture
drift checks and production build passed. Initial lint caught a lambda assignment;
it was corrected to a local function before final checks. Actual commands:
`ruff format backend/app/replay backend/tests/test_replay_angles.py`,
`ruff check backend/app/replay backend/tests/test_replay_angles.py`, then
`scripts/test-all.ps1` (backend tools from the existing venv). No browser or device
check was added for these non-integrated pure functions.

## Still pending

D-01–D-08 retain their existing approval status. P3 must provide geometry, active
sides, reference/first-angle definitions and valid-mask/frame mapping. P1 must
coordinate schemas, session selection, actor/assignment and persistence. Final
missingness policy, duration/config calibration, complete-repetition coverage and
cross-language schemas require affected-owner review. The internal PoC is not a
shared contract freeze and is not imported by the application orchestrator.

Slow smooth movement may resemble a hold. Median progress can hide asymmetric
movement; insufficient movement in either side withholds the PoC result. No camera
validation, learned classification, clinical data or end-to-end acceptance is claimed.
No new dependency, shared schema, route, auth, migration, fixture or other member's
module changed. No push or merge is authorised by this follow-up.
