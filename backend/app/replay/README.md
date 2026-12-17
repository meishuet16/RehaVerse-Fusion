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

## Phase 04 internal candidate boundary (C0 blocked)

`app.replay.candidate_adapter.evaluate_angle_candidate(binding, reference, attempt,
*, pause_config=DEFAULT_PAUSE_CONFIG, alignment_config=DEFAULT_DTW_CONFIG)` consumes
private CandidateReference/CandidateAngleInput dataclasses with already extracted
bilateral AngleTracks and exact received-position masks/ID lists. It reuses the
existing algorithms and validates binding/gate/version/mask facts before numeric
work; it does not extract landmarks, infer cadence, calculate a gate or authenticate.
Result CandidateReplay carries `INTERNAL_NOT_C0_APPROVED`, configs/versions and
explicit unavailable/partial semantics. No PoseSequence/public adapter or endpoint.

P3 has no geometry/feature/gate implementation or approved landmark fixtures yet;
D-01/D-02/D-03/D-05/D-07 remain open/proposed. Shared models/schema/generator unchanged.
Actual typed synthetic input/computed output/rejection, exact command, schema gaps
and P1/P3 handoff: `docs/replay/P4_PHASE04_VERIFICATION.md` and
`docs/replay/evidence/P4_PHASE04_CANDIDATE_EXAMPLE.json`. Synthetic approval/gate facts
are test doubles, not real approval or full landmark pipeline evidence.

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

## Phase 03 pause handoff

Reuse `app.replay.angle_pause.measure_angle_holds`; output stores canonical
`duration_ms` (`longest_ms` is a compatibility alias), versioned config and all
qualifying original-time intervals. Gap cases retain partial diagnostic intervals
but withhold the total duration. Equal longest intervals select the earliest.
Algorithm version is now `p4-internal-angle-pause-v2`; prior v1 evidence is historical.

`app.replay.track_pause.measure_track_holds` is a P4-private candidate wrapper with
explicit reference side/excursion metadata, received-position mask and required
external quality_status. It does not implement P3's gate or approve a shared service
signature. P1/P3 production adapter/schema review is still pending.

Run from backend: `python -m app.replay.pause_experiment`; actual annotation errors
and synthetic noise-sensitivity output are retained in
`docs/replay/evidence/P4_PHASE03_PAUSE_EXPERIMENT.json`. See
`docs/replay/P4_PHASE03_VERIFICATION.md` for complete limitations and test results.

## Phase 08 saved replay boundary

Pure private saved_read_policy checks P1-derived eligibility/resource facts only.
It provides no authentication, repository or public route. Controlled frontend
consumer and test-only providers cover loading/binding/error/race behavior while
P1 identity, assignment, domain persistence and approved response DTO remain absent.
Actual saved replay integration is BLOCKED. See
`docs/replay/P4_PHASE08_VERIFICATION.md` for commits, checks and local handoff.

## Phase 10.1 coverage proposal

DTW config v2 uses P4-private observation-gap-v1 (provisional250ms). Scan ORIGINAL
received observations before filtering/selection; default reject remains. Explicit
exclude returns PARTIAL coverage/gap/excluded IDs even at zero cost. Candidate pause
and alignment gap bounds must agree. Incomplete original endpoints remain diagnostic
only, not render-ready; frontend rejects that phase path. No approved C0/public
contract change. See docs/replay/P4_PHASE10_1_VERIFICATION.md and consolidated
P4_P1_P3_INTEGRATION_HANDOFF.md for tests, default-run blocker and owner decisions.
