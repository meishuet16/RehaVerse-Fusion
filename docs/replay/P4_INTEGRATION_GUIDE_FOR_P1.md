# P4 integration guide for P1

Source baseline `4fd6c55`. P4 remains INTEGRATION_PENDING. The interfaces below
exist in source. Use the confirmed [shared contract](../contracts/SHARED_INTERFACE_CONTRACT_V1.md)
for HTTP data. Private types remain internal. See the
[integration checklist](P4_SHARED_INTERFACE_APPROVAL_CHECKLIST.md) for implementation
details. P1 owns orchestration, auth, persistence and app routes. P4 owns replay
and review behaviour. Coordinate changes to P4 with its owner.

## Analysis and persistence

Import `analyse_perception_pair(reference, attempt, exercise, config, binding)`
from `app.replay.perception_adapter` in
`backend/app/replay/perception_adapter.py`. Inputs are P3-compatible
`PoseSequence` values, `ExerciseId`, `FeatureConfig` and `ReferenceBinding`.
Return is `IntegratedReplay` with prepared P3 outputs, replay, shared scalar
`PauseResult`, fuzzy/crisp results and source/config binding. The wrapper calls
P3 once and passes the measured pause to P3 reasoning. For an already prepared
pair use `prepare_bound_pair(reference, attempt, exercise, config, binding)`
and `adapt_prepared(pair, reference, attempt, exercise, config, binding)`.
An ordinary `PreparedPair` is rejected. Binding hashes detect changes, not
authorization or approval. Obtain the actual approved revision from storage.

Validate actor, session ownership, approved reference revision, exercise and
capture boundaries before analysis. Preserve both original sequences and producer
versions. Inspect quality, result status and reason codes. Input errors raise
`ValueError` / `ReplayInputError`; quality rejection produces unavailable
results. Never substitute zero for missing pause or priority. Persist only after
implementation of the shared v1 DTOs. Keep the original analysis immutable and store its
session and exact reference revision, original frame IDs/times, masks, alignment
path and coverage, pause intervals and algorithm/config versions. The shared
`PauseResult` exposes the longest interval and duration; the private
`IntegratedReplay.replay.pause` retains interval detail. Use the shared schema to serialize
it under D-02/D-07 before storage. No domain migration or save endpoint exists yet.
Tests `backend/tests/replay/test_perception_integration.py` and
`test_phase10_10_binding.py` cover the actual wrapper and rejection.

## Saved replay and navigation

`frontend/src/features/replay/index.ts` exports `SavedReplayConsumer`,
`SavedReplayProvider`, `SavedReplaySelection`, `SavedReplaySnapshot` and
`ReplayWorkspace`. The consumer takes `{selection: SavedReplaySelection | null,
provider: SavedReplayProvider}`; provider is `(sessionId: string, signal:
AbortSignal) => Promise<unknown>`. Selection contains sessionId, analysisId,
referenceId and referenceRevision. The consumer validates private snapshot identity,
versions and view, cancels stale requests and renders unavailable states on failure.
See `components/SavedReplayConsumer.tsx` and `lib/savedReplaySnapshot.ts` under
the replay feature. A future provider must use the existing shared HTTP client,
shared response decoding and server authorization. The private snapshot is not
the server wire format. Translate the shared response into the private view.

`ReplayWorkspace` takes `{selectedSourceKey: string | null, state:
ReplayViewState | null}`. It checks source identity and quality before showing
replay or evidence. `EvidencePanel` in `components/EvidencePanel.tsx` takes
`{entries: readonly EvidenceEntry[], liveModelEnabled?: boolean,
liveModelApproved?: boolean}`; use supplied provenance and uncertainty.
Learned evidence is gated. Never infer a live model result. Tests include
`frontend/tests/p4-saved-phase08.test.tsx`, `p4-request.test.ts` and
`p4-integrated-evidence.test.tsx`.

The sessions page is currently an empty state. P1 must supply real authorised
list/detail data and use the route/query convention under D-06. Resolve the
selected ID through the server and bind the response to the selected analysis
and reference revision. Existing `/motion-mirror` does not load a saved session.
Do not put pose data or authority in the URL. Clear old content on selection,
denial, deletion and logout. Missing or concealed resources must follow D-08.

## Identity and review transactions

`app.api.deps` has no CurrentActor dependency yet. The frontend demo account
and WorkspaceGate are presentation only. P1 must resolve the actor server-side,
verify trainee ownership or supervisor assignment on every read, and require an
assigned supervisor for writes. Choose 401/403/404 behaviour under D-08.
`backend/app/replay/saved_read_policy.py` offers
`check_saved_replay_read(facts: SavedReplayFacts) -> SavedReplayReadDecision`
for private policy over trusted facts. It does not authenticate or retrieve data.

In `backend/app/review/domain.py`, import `parse_review_command(payload)`,
`create_review_plan(context, command, history)` and
`read_review_audit(context, history, *, reviewer_pseudonyms,
permitted_trainee_event_ids)`. The first rejects extra fields, the second
returns an uncommitted `PlannedReview`, and the third projects permitted
history. `ReviewProblem.code` identifies failures. Context and disclosure
permissions must come from server records. `Database.transaction()` in
`app.db.connection` provides an IMMEDIATE transaction, not domain storage.
P1 and P4 implement a new migration and repository for immutable originals,
review sequence and actor-scoped idempotency receipts. Recheck authorization,
resource binding and revision inside the transaction, load full history, plan,
append and commit atomically. Return success only after commit. Reject changed
payload under the same key, handle concurrent writes and roll back failures.
Linked deletion must remove attempt data and reviews without deleting shared
references or disclosing cached receipts. Tests `backend/tests/test_review_domain.py`
and `test_review_phase09.py` cover pure planning only.

`frontend/src/features/review/ReviewQueuePanel.tsx` exports
`ReviewQueuePanel` with `ReviewQueuePanelProps` including queue,
selectedSessionId, detail, select, submit and refresh. The submit callback
is `ReviewSubmit = (draft, signal) => Promise<ReviewOutcome>` in
`ReviewPanel.tsx`. Supply confirmed server receipts; do not synthesize success.
The default workspace has no live provider. Exercise denied, stale, network,
retry and draft clearing with `frontend/tests/p4-review-phase10.test.tsx`.
P4 owns the review API and UI integration with P1's approved services.

## Playback and optional 3D

`frontend/src/features/replay/lib/playbackClock.ts` exports
`new PlaybackClock(duration, scheduler?)` with play, pause, seek, restart,
setSpeed, subscribe and getSnapshot. `hooks/useReplayClock.ts` manages the
React clock lifecycle. `lib/originalTimeline.ts` selects original frames and
`lib/phaseTimeline.ts` resolves supplied path pairs. A renderer consumes the
selected `DisplayFrame` and `DisplayEdge` from `lib/displayFrames.ts`.
P1 may connect optional 3D rendering to those frames and the same clock.
Do not create a second clock or alignment. P3/P1 supply the versioned projection and edge mapping. Preserve gaps and original timing. See
[renderer handoff](P4_RENDERER_HANDOFF.md) and `frontend/tests/p4-playback.test.tsx`,
`p4-renderer.test.tsx`. P4 retains the 2D regression suite.

## C0 request and response examples

The shared session create request and response are in
[`session-create.json`](../../contracts/shared/v1/examples/session-create.json)
and [`session-created.json`](../../contracts/shared/v1/examples/session-created.json).
The shared replay envelope is
[`replay-unavailable.json`](../../contracts/shared/v1/examples/replay-unavailable.json).
Use the [C0 API table](../contracts/SHARED_INTERFACE_CONTRACT_V1.md)
for review requests, receipts and conflict handling. These define the shared wire shapes.
Validate the server response against the approved schema before mapping to
the private consumer. Map 401 to sign-in, 403/404 to unavailable access,
409 to refresh and 422 to invalid input. Never treat a 404 as confirmed deletion.

From the repository root with the backend environment run
`python -m pytest tests/contracts/test_shared_contract_v1.py -q`.
From frontend run `npm test -- --maxWorkers=2 tests/p4-saved-phase08.test.tsx
tests/p4-review-phase10.test.tsx`. Production services still need their own
authorization, transaction, deletion and navigation tests.
