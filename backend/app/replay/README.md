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

## Phase 02 DTW handoff

`app.replay.track_alignment.align_tracks(reference, attempt, config)` accepts
internal AngleTracks with compatible exercise/sides/feature/profile metadata.
`app.replay.angle_dtw.align_angles` computes exact observed-point DTW without
sampling. Frozen DtwConfig records caps/version and defaults to rejecting missing
data. Explicit `missing_policy="exclude"` filters only DTW numeric inputs, returns
excluded original IDs/gap metadata and does not override P3's gate. Production
adapter/schema approval remains pending; no endpoint is registered.

Run from backend: `python -m app.replay.dtw_experiment --repeats 5` for actual
DTW-only fixture costs, path, config and local timing. See
`docs/replay/P4_PHASE02_VERIFICATION.md` for verified results and limitations.
