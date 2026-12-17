# Parallel integration handoff verification

Source baseline `4fd6c55` on main. P4 remains INTEGRATION_PENDING.
The guides describe existing code and proposals for future integration.
No production API, approval, migration or new algorithm was added.

## Synthetic review example

Run from `backend`. These are test fixtures with simulated trusted facts, not
production identity or storage. The result is an uncommitted plan.

```python
from app.review.domain import create_review_plan
from tests.test_review_domain import CONTEXT, COMMAND

plan = create_review_plan(CONTEXT, COMMAND, ())
assert plan.session_id == CONTEXT.session_id
assert plan.sequence == 1
```

For renderer-independent playback and saved data consumption, run the
frontend tests listed below. They use controlled synthetic inputs, including
stale requests and unavailable frames.

## Source inventory

| Source | Interface and behaviour |
|---|---|
| `backend/app/replay/angle_dtw.py` | `align_angles(reference, attempt, config=DEFAULT_DTW_CONFIG) -> AngleAlignment` uses bounded deterministic DTW. Invalid inputs raise ValueError. Default missing policy rejects gaps. |
| `backend/app/replay/angle_pause.py` | `measure_angle_holds(samples, reference_excursions_deg, config=DEFAULT_PAUSE_CONFIG) -> AnglePause` uses original time, returns intervals and measured duration or unavailable. Zero requires full observation. |
| `backend/app/replay/pause_candidate.py` | `candidate_pause(samples, excursions, config=WindowConfig())` returns an experimental window-slope result. Keep it separate from the default. |
| `backend/app/replay/perception_adapter.py` | `prepare_bound_pair`, `adapt_prepared` and `analyse_perception_pair` bind actual sources, config and prepared content. Quality rejection retains reasons and withholds dependent results. See P3 guide. |
| `backend/app/replay/candidate_adapter.py` | `evaluate_angle_candidate(binding, reference, attempt, *, pause_config, alignment_config) -> CandidateReplay` checks external approval, quality, versions and identity. Private input facts do not confer authority. |
| `backend/app/replay/track_alignment.py` and `track_pause.py` | `align_tracks(reference, attempt, config=DEFAULT_DTW_CONFIG)` and `measure_track_holds(attempt, reference, received_mask, *, quality_status, config=DEFAULT_PAUSE_CONFIG)` preserve frame association. |
| `backend/app/review/domain.py` | `parse_review_command`, `create_review_plan`, `read_review_audit` validate private commands and history. A plan is not committed. Failures raise ReviewProblem. |
| `frontend/src/features/replay/lib/playbackClock.ts` | `new PlaybackClock(duration, scheduler=browserScheduler)` supports play, pause, restart, seek, setSpeed and subscription. `useReplayClock(duration, source, scheduler?)` resets on source change and pauses on cleanup. |
| `frontend/src/features/replay/components/SkeletonRenderer.tsx` | `SkeletonRenderer({frame, edges, label, series})` draws supplied display points and returns unavailable for invalid frames. `SkeletonViewport({label, series, children?, emptyText?, footer?})` provides a container. |
| `frontend/src/features/replay/lib/originalTimeline.ts` and `phaseTimeline.ts` | `originalFrameAt(frames, elapsedMs, maxGapMs?)` selects observations. `resolvePhasePath(reference, attempt, path, maxGapMs?)` validates original-ID pairs and gaps. |
| `frontend/src/features/replay/components/ReplayWorkspace.tsx` | `ReplayWorkspace({selectedSourceKey, state})` validates identity and gate before showing replay and evidence. |
| `frontend/src/features/replay/components/SavedReplayConsumer.tsx` | `SavedReplayConsumer({selection, provider})` validates private snapshots, cancels stale requests and handles failure. No live provider exists. |
| `frontend/src/features/replay/components/EvidencePanel.tsx` | `EvidencePanel({entries, liveModelEnabled?, liveModelApproved?})` displays supplied evidence and gates learned estimates. |
| `frontend/src/features/review/ReviewQueuePanel.tsx` | `ReviewQueuePanel({queue?, selectedSessionId?, detail?, select?, submit?, refresh?})` uses controlled data. `ReviewPanel({state, submit?, refresh?, onAccessLost?})` retains drafts on retry and clears protected content on access loss. |

## Verification

- From backend, `.venv/Scripts/python -m pytest tests/replay/test_perception_integration.py tests/replay/test_phase10_10_binding.py tests/replay/test_phase02_dtw.py tests/replay/test_phase03_pause.py tests/replay/test_pause_candidate.py tests/replay/test_phase08_saved_policy.py tests/test_review_domain.py tests/test_review_phase09.py -q` passed 141 tests.
- From frontend, `npm test -- --maxWorkers=2 tests/p4-saved-phase08.test.tsx tests/p4-request.test.ts tests/p4-playback.test.tsx tests/p4-renderer.test.tsx tests/p4-integrated-evidence.test.tsx tests/p4-review-phase10.test.tsx` passed 51 tests in 6 files.
- The Python example in the P3 guide was extracted and executed from backend.
  Its assertions passed using synthetic landmarks.

These targeted checks cover existing private functionality. They do not prove
real authorization, persistence, camera calibration or production acceptance.
No full suite was rerun for this documentation change.

## Remaining P4 work

1. Review and agree D-01 through D-08 with affected owners. Coordinate any
   necessary changes to P4 adapters and shared DTOs.
2. Integrate the approved replay mapping and MotionMirror UI with P1's real
   saved resources and P3's approved projection. Verify both exercises, timing,
   missingness and navigation.
3. Implement P4 review API integration with P1's authorised transactions after
   the service and migration exist. Verify concurrency, idempotency, rollback,
   restart, deletion and denied access.
4. Run cross-module acceptance and report actual results. Preserve the default
   pause and experimental candidate. Optional 3D belongs to P1.

P1 and P3 may wire existing P4 interfaces within their own modules as the
prerequisites are agreed. No additional independent phase is scheduled.
Loh Su Ting must verify and explain the AI-assisted handoff under the course
policy.
