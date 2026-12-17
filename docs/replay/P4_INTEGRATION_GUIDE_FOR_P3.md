# P4 integration guide for P3

Baseline `4fd6c55`. P3 owns quality, landmark geometry, features and fuzzy
reasoning. P4 owns DTW, original-time pause and replay. Reuse both implementations.
The adapter is private and provisional pending the
[shared decisions](P4_SHARED_INTERFACE_APPROVAL_CHECKLIST.md).

## Producer and consumer

From `app.perception` (`backend/app/perception/handoff.py`),
`prepare_pair(reference, attempt, exercise_id, *, feature_config=None,
quality_config=None) -> PreparedPair` validates sequences and computes
bilateral angle rows and spatial features. It returns reference_quality,
attempt_quality, reasons, features and reference_angles/attempt_angles. Rows
carry frame_index, t_ms, valid, angles_deg and extractor_version. Masks index
received positions. Keep invalid rows, original IDs and times. Do not infer
missing slots from sparse IDs. A rejected pair has reasons and empty angle rows.
The P4 adapter requires strict increasing times and LEFT then RIGHT channels.
Agree duplicate time, gaps and denominator policy under D-03.

For the bound path import `app.replay.perception_adapter`. Actual signatures
are `prepare_bound_pair(reference, attempt, exercise, config, binding)` and
`adapt_prepared(pair, reference, attempt, exercise, config, binding)`.
The first returns `BoundPreparedPair` wrapping the actual P3 result. The second
returns `IntegratedReplay`. Passing a raw PreparedPair, changing sources,
configuration or prepared content raises ReplayInputError. Do not construct
bindings from client approval flags. The trusted reference revision must come
from P1. Alternatively `analyse_perception_pair(reference, attempt, exercise,
config, binding)` performs both steps once.

The adapter supplies the existing `ReferenceExcursions` from P3 per-side
features. It calls `evaluate_angle_candidate(binding, reference, attempt, *,
pause_config=..., alignment_config=...)` in `app.replay.candidate_adapter`.
That uses P4's original-time pause and DTW, preserving original IDs. Lower-level
functions in `app.replay.angle_pause` and `app.replay.angle_dtw` are
`measure_angle_holds(samples, reference_excursions_deg, config=...)` and
`align_angles(reference, attempt, config=...)`. Track-level equivalents in
`app.replay.track_pause` and `app.replay.track_alignment` are
`measure_track_holds(attempt, reference, received_mask, *, quality_status,
config=...)` and `align_tracks(reference, attempt, config=...)`.
Use the bound orchestration for production integration after approval so
quality and provenance checks are retained. Never rerun DTW to measure pause.

`IntegratedReplay.pause` is the shared scalar PauseResult. The wrapper calls
`PreparedPair.priorities(pause) -> tuple[FuzzyResult, FuzzyResult]` for fuzzy
and crisp results. Preserve null duration, unavailable priority, quality and
reason codes. Zero means measured no pause. Full intervals remain in the
private replay result. Never replace the default pause with the experimental
window candidate in `app.replay.pause_candidate`.

## Executable synthetic example

Run from `backend` with its test environment. The helpers below are test-only
synthetic landmarks, not approved recordings or production authentication.

```python
from app.contracts.models import ExerciseId
from app.perception import FeatureConfig
from app.replay.perception_adapter import ReferenceBinding, prepare_bound_pair, adapt_prepared
from tests.replay.test_perception_integration import sequences

reference, attempt = sequences()
exercise = ExerciseId.FORWARD_ARM_RAISE
config = FeatureConfig(up_vector=(0, -1, 0))  # synthetic coordinate system only
binding = ReferenceBinding("synthetic-reference", 1, True)  # test fact only
pair = prepare_bound_pair(reference, attempt, exercise, config, binding)
result = adapt_prepared(pair, reference, attempt, exercise, config, binding)
assert round(result.pause.duration_ms) == 1500
assert result.fuzzy.priority == "MEDIUM"
```

Run `python -m pytest tests/replay/test_perception_integration.py
tests/replay/test_phase10_10_binding.py` from `backend` for both exercises,
source mutation, rejected quality, sparse IDs and absent calibration. Tests
exercise both category bindings on synthetic geometry. Real exercise/viewpoint
validation remains a separate P1/P3 task.

## Landmarks and display

P3's `backend/app/perception/configs/spatial_features.json` maps LEFT
shoulder/elbow/hip to 11/13/23 and RIGHT to 12/14/24. Camera overlay also
uses wrists 15/16. `CameraStage` emits WORLD_M points and timestamps.
Image landmarks drive the camera overlay, while world coordinates drive
geometry. Neither provides an approved saved replay projection. The default
up vector is null. P3 and P1 must agree calibration, coordinate axes, mirroring,
edges, visibility and versioning for P4's private 0–100 display frames.
Do not project by per-frame min/max scaling. Supply original time and explicit
continuity. Test left/right, both exercises, missing joints and occlusions
with common fixtures under D-05. P1 owns capture/session orchestration.

## Candidate mapping and verification

The P1 orchestration supplies reference and attempt sequences and a trusted
reference binding. The [C0 submission example](../../contracts/candidate/v1/examples/analysis-submission.json)
shows the proposed request. The [unavailable response](../../contracts/candidate/v1/examples/replay-unavailable.json)
shows how to preserve a rejected result. Neither endpoint exists yet.
P3 returns `PreparedPair` to the bound adapter, which returns
`IntegratedReplay`. Map that result only after agreement on the
[candidate schema](../contracts/SHARED_INTERFACE_CONTRACT_V1_CANDIDATE.md).
Use `ReplayInputError.code` for invalid binding and retain quality reasons
for unavailable measurements. Do not expose private digests as credentials.

From the repository root run `python -m pytest tests/contracts/test_c0_candidate.py -q`
with the backend environment. Run the P3 and P4 tests in their own modules
when producer or adapter behavior changes.
