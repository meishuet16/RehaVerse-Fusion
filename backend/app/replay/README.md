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

## P4 internal angle PoC (12 Dec 2026)

The follow-up user instruction authorises independent work while shared dependencies
remain open. `angle_inputs.py`, `angle_dtw.py` and `angle_pause.py` now implement
private synthetic angle experiments. These are NOT the planned shared signatures
above, not PoseSequence adapters and not registered endpoints. See
`docs/replay/P4_INTERNAL_ANGLE_POC.md` for actual scope, checks and limitations.
