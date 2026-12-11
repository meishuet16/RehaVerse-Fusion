# backend/app/perception — owner P3 (Christ Ting Shin Ling)

Landmark validation, Quality Gate (thresholds calibrated by P1), spatial feature
extraction (range deficit, trunk lean), Mamdani fuzzy inference and the crisp
threshold baseline, with explainable fired rules.

**Phase 0:** not implemented. Planned pure functions (draft contract §3):

```python
validate_sequence(sequence, exercise_id, quality_config) -> QualityResult
extract_spatial_features(reference, attempt, masks, feature_config) -> SpatialFeatures
infer_priority(features, rule_config) -> FuzzyResult
infer_crisp(features, crisp_config) -> FuzzyResult
```

Functions are invoked by the P1 orchestrator; do not add a second public `/analyse` route.
Do not implement pause measurement here (owned by P4).
