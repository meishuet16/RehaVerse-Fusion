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
```

Versioned defaults live under `configs/`. The 80% usability gate, sample minimums,
membership breakpoints, and crisp thresholds are engineering starting values, not
clinical thresholds; P1/P3 must record calibration decisions before held-out evaluation.
`extract_spatial_features` returns a P3 `SpatialFeatures` value that preserves per-side
excursions and calibrated-vertical lean fields pending the shared contract freeze.

Functions are invoked by the P1 orchestrator. P3 consumes pause duration from P4 and
does not implement pause measurement, DTW, persistence, or API routing.
