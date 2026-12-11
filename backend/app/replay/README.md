# backend/app/replay — owner P4 (Loh Su Ting)

DTW alignment for phase-aligned replay and original-time pause measurement, plus the
replay payload (`GET /sessions/{id}/replay`).

**Phase 0:** not implemented. Planned pure functions (draft contract §3):

```python
measure_pause(sequence, mask, pause_config) -> PauseResult   # original timing only
align_dtw(reference, attempt, masks, alignment_config) -> AlignmentResult
```

Open decision: the pause interface needs reference excursion / reference features
(see docs/decisions/OPEN_INTERFACE_DECISIONS.md, D-01).
