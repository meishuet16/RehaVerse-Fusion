# backend/app/perception — owner P3 (Christ Ting Shin Ling)

Landmark validation, Quality Gate (thresholds calibrated by P1), spatial feature
extraction (range deficit, trunk lean), Mamdani fuzzy inference and the crisp
threshold baseline, with explainable fired rules.

**P3 local implementation:** deterministic pure services and module-scoped tests are
implemented here. P1 still owns route registration, session orchestration, persistence,
and Quality Gate calibration; this package deliberately adds no public `/analyse` route.

The callable surface is:

```python
validate_sequence(sequence, exercise_id, quality_config=None) -> QualityResult
extract_spatial_features(reference, attempt, masks, feature_config=None) -> SpatialFeatures
infer_priority(features, rule_config=None, pause_duration_ms=None) -> FuzzyResult
infer_crisp(features, crisp_config=None, pause_duration_ms=None) -> FuzzyResult
project_sequence(sequence, mask, continuity, profile) -> list[display frame]
prepare_pair(reference, attempt, exercise_id, feature_config=...) -> PreparedPair
```

Versioned defaults live under `configs/`. The 80% usability gate, sample minimums,
membership breakpoints, and crisp thresholds are engineering starting values, not
clinical thresholds; P1/P3 must record calibration decisions before held-out evaluation.
`extract_spatial_features` returns a P3 `SpatialFeatures` value that preserves per-side
excursions and calibrated-vertical lean fields pending the shared contract freeze.

Functions are invoked by the P1 orchestrator. P3 consumes pause duration from P4 and
does not implement pause measurement, DTW, persistence, or API routing.
After validation, `PreparedPair.feature_result(pause)` maps the measurements into
the current analysis contract. An unmeasured pause remains null. The shared v1
contract in the P4 handoff has additional fields and still needs P1's mapping.

The replay projection accepts an explicit versioned orthographic profile with fixed
origin, orthonormal axes and bounds. It preserves frame IDs, timestamps and supplied
continuity, omits unavailable or out-of-bounds joints, and never rescales each frame.
The caller must persist the profile version and agree camera calibration and framing
with P1 and P4. MediaPipe world landmarks are hip-centred estimates, so this
projection cannot recover camera translation or guarantee perspective equivalence.
No real-world profile is supplied or validated. Synthetic projection tests do not
constitute camera calibration or end-to-end acceptance evidence.

## m07 A3 geometry handoff

`m07.kinect_geometry` consumes P2's reconstructed original frame × 22 × 3
positions. Call P2's `datasets.kinect_m07.author_positions` on paired raw position
and angle arrays first. Select s07/s10 LEFT and the other published subjects RIGHT.
The geometry uses upper-arm to forearm origins (7→8 or 11→12), chest→waist
(2→0) torso-down, linear P95−P05 excursion and P95 absolute tilt. Supply the
vertical explicitly. The author's +Y display convention is available for a
labelled methodological sensitivity analysis. Gravity calibration and the
paper/author-code rotation discrepancy remain unresolved.

`compare_m07` selects each episode's fixed anatomical active side before
training-only medoid reference selection and deficit calculation. It accepts
episodes assigned to P2's frozen outer folds. Inactive-side missing geometry does
not exclude a usable active side. Unknown subjects need an explicit side or
abstain. A side conflicting with a published subject raises an error.
Config hashes, geometry version, method versions, fold/pooled counts and
coverage accompany the output. Trial rows remain restricted local evidence.
The current search budget remains zero for both methods. No pause is imputed.

The raw archives and frozen P2 split manifest are absent in this local checkout.
The new regressions verify synthetic geometry and subject separation. Actual A3
results require the agreed reconstruction/vertical interpretation, permitted raw
files, dataset fingerprint and P2 split hash before running and reporting.
