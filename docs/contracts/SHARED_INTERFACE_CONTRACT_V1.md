# Shared interface contract v1

Status **CONFIRMED**. The requester confirmed the shared contract as the
team's integration baseline on 17 December 2026. Named individual sign-offs
were not supplied. Baseline main was `4fd6c55`. P1 coordinates implementation
with P2, P3 and P4. The canonical contract source is
`contracts/shared/v1/models.py`. Generate JSON Schema and TypeScript with
`python scripts/export_shared_contract.py` and verify with `--check`.
Cross-field Python validators are not fully expressed in JSON Schema or
TypeScript. Validate at the server boundary and in the client decoder.
The existing runtime models remain in place until their owners integrate
this contract. The shared v1 namespace differs from the older runtime v1
shape, so adapters must explicitly map fields during rollout. The routes and services below still need implementation.

## Data conventions

- Exercise IDs are `FORWARD_ARM_RAISE` and `SHOULDER_ABDUCTION`.
  One bounded bilateral repetition uses a matching approved reference and
  capture profile. IDs are opaque server-issued strings. A Binding identifies
  session, analysis, reference, immutable positive reference revision and exercise.
- Frames carry original nonnegative integer IDs and elapsed milliseconds from
  capture origin. Both strictly increase in this contract. Sparse IDs do not
  prove missing slots. Preserve failed detections with empty landmarks.
  Do not fabricate frames for gaps. The received ID vector binds each mask
  position to an original frame. Gap-before IDs identify discontinuities.
- `WORLD_M` means MediaPipe world coordinates in metres. Anatomical left
  shoulder/elbow/hip IDs are 11/13/23 and right 12/14/24. Wrists 15/16
  support framing. Angles are degrees. Image coordinates, world coordinates
  and 0–100 display coordinates are distinct. Mirror only the display.
  P1/P3 supply the versioned coordinate transform, vertical calibration, view and edge mapping during implementation.
- Retain source, pipeline, framing, coordinate, feature, quality, calibration,
  rule, pause and alignment versions. Audit times are timezone-aware ISO 8601,
  emitted in UTC. No direct personal identifiers in movement records.
- The shared wire version is `1.0`. Reject unknown versions and
  unexpected fields. Numeric values must be finite. Null means unavailable.
  Unassessable quality withholds alignment and priority. Partial coverage
  remains visible. A measured zero pause requires sufficient observation.
  An unavailable pause has null duration and reasons. Do not infer a
  measured zero from an absent field.

## Producer and consumer

`app.perception.prepare_pair` returns P3 `PreparedPair` with quality,
per-side features and angle rows. `app.replay.perception_adapter` provides
`prepare_bound_pair(reference, attempt, exercise, config, binding)` and
`adapt_prepared(bound, reference, attempt, exercise, config, binding)`.
Prefer `analyse_perception_pair` for the combined operation. Binding digests
detect source/config changes. They do not prove identity or approval. P1
supplies approved reference facts from storage. The shared `PreparedInputs`
records original IDs, timestamps, left/right angles, versions and digests.
Quality reasons remain attached to rejected results.

The adapter uses P4's original-time pause before DTW. `Pause` records
original interval IDs and times, longest duration and algorithm/config version.
The shared scalar PauseResult currently exposes only the longest interval.
P3's `PreparedPair.priorities(pause)` consumes the actual scalar result.
The adapter retains full intervals in its private replay result. Keep the
default algorithm and experimental candidate separate. The conversion
must retain their provenance and never replace a missing pause with zero.

`AnalysisView` carries the two source sequences, quality masks, feature
excursions, absolute and relative lean, alignment pairs of original IDs,
costs, coverage and gap metadata, priority, fired rules and statements with
source references. The contract includes full world landmarks for authorised
server-side interchange. For browser delivery, P1/P3 provide the minimal versioned display projection
and validate the DTO before exposing it. Never send raw video. The
private `ReplayViewState` is not this wire type. P4 converts an approved
projection into `DisplayFrame` and `DisplayEdge` for `SkeletonRenderer`,
`OriginalReplayPlayer`, `ComparisonPlayer` and `ReplayWorkspace`.
`SavedReplayConsumer` expects a validated private snapshot from a provider.
P1's optional renderer consumes the same frames and clock. No 3D work is
included here.

## HTTP interface

These paths define the integration interface. The current router does not register these services.
P1 owns authentication, sessions, reference storage and router registration.
P4 owns review API and replay integration with P1's services. Use the existing
success envelope `{data, request_id}` and error envelope
`{error: {code, message}, request_id}`. Examples are in
`contracts/shared/v1/examples/` and are synthetic schema examples.

| Method and path | Request | Success data | Owner |
|---|---|---|---|
| GET /api/v1/sessions | Authenticated actor | SessionView array | P1 |
| GET /api/v1/sessions/{session_id} | Resource ID | SessionView | P1 |
| GET /api/v1/references/{reference_id}/revisions/{revision} | Exact revision | ReferenceView | P1 |
| POST /api/v1/sessions | SessionCreate | SessionCreated | P1 |
| POST /api/v1/sessions/{session_id}/analyse | AnalysisSubmission | SessionView | P1 with P3/P4 |
| POST /api/v1/sessions/{session_id}/save | No body | SessionView | P1 |
| GET /api/v1/sessions/{session_id}/replay | Resource ID | AnalysisView | P1 retrieval, P4 replay mapping |
| DELETE /api/v1/sessions/{session_id} | Resource ID | DeletionReceipt | P1 |
| GET /api/v1/sessions/{session_id}/reviews | Resource ID | ReviewHistory | P4 with P1 authorization |
| POST /api/v1/sessions/{session_id}/reviews | ReviewRequest | ReviewReceipt | P4 with P1 transaction |

These paths, status codes and models define the shared interface. The request
contains no actor, role or server audit time. The server verifies identity,
ownership or supervisor assignment for every resource and derives audit data.
Only assigned supervisors may write. Return 401 for missing identity.
Conceal inaccessible resources with 404. Use 403 for role-gated actions
where no resource existence is disclosed. 409 means revision or idempotency
conflict, 422 invalid data, 503 unavailable service. Avoid revealing whether
a concealed resource exists. The shared error subset omits optional details
supported by the current envelope. Do not return raw exception text.

Example review request

```json
{"action":"CORRECT","statement_id":"synthetic-statement","text":"The observed pause needs another review.","reason":"The source interval is incomplete.","analysis_id":"synthetic-analysis","reference_revision":1,"expected_revision":0,"idempotency_key":"synthetic-request-1","supersedes_id":null}
```

Example conflict response

```json
{"error":{"code":"CONFLICT","message":"The review revision changed. Refresh before retrying."},"request_id":"synthetic-request"}
```

See `review-receipt.json`, `review-history.json`, `replay-unavailable.json`,
`analysis-submission.json`, `session.json`, `reference.json` and
`deletion.json` for the other shapes. The unavailable example is deliberately
not an assessable recording. A submission contains an attempt and reference
selector. The server resolves the approved reference and actor. Reject
withdrawn or mismatched revisions. Store immutable analysis and source bindings
with versioned results. A review transaction rechecks access and revision,
reads complete history, plans the event, appends it and saves the idempotency
receipt atomically. Same actor/key/payload returns the committed receipt only
after authorization. Changed payload conflicts. Roll back all writes on
failure. Deletion removes linked attempt, analysis, review and receipts under
the approved protocol, while preserving shared references. P1 owns migrations.
The private review planner in `app.review.domain` does not implement storage.

Create returns an opaque session ID before an analysis exists. Analyse checks
the selector against the created session and stores the immutable result.
Save marks a complete assessable analysis as saved without recomputation.
Retry keys are scoped to actor, operation and resource. Reusing a key with a
different body conflicts. Incomplete or rejected analyses cannot be saved as
successful sessions. See `session-create.json` and `session-created.json`.

## Navigation

Use `/sessions` for list, `/sessions/:id` for detail,
`/motion-mirror?sessionId=:id` for saved replay and
`/supervisor?tab=reviews` for the queue. Use
`/supervisor?tab=reviews&sessionId=:id` for selection. P1 owns route
registration. Resolve IDs through authorized services, restore the exact
analysis and reference revision, and clear stale content on selection,
logout, denial or deletion. A missing resource is not proof of deletion.
Existing navigation only supplies the base paths and tab query.

## Compatibility and rollout

The shared contract adds explicit binding, bilateral rows, complete pause intervals,
coverage and review revision/idempotency fields. Current shared AlignmentStep
indices do not establish original IDs, and current ReviewEvent lacks the
transaction receipt fields. Map explicitly during integration. Never reinterpret
existing stored indices or overwrite original feedback. Migrations require
P1 review and new numbered files. Existing persisted data, if any, needs an
explicit versioned migration or an unavailable result. JSON Schema cannot
enforce all relationships, and the shared TypeScript is a compile-time view.
See [the decision checklist](../replay/P4_SHARED_INTERFACE_APPROVAL_CHECKLIST.md)
and [the phase plan](../replay/P4_C0_INTERFACE_FIRST_ROADMAP.md).

## Verification

Run `python scripts/export_shared_contract.py --check` and
`python -m pytest tests/contracts/test_shared_contract_v1.py -q` with the backend
environment from the repository root. Tests use actual P3/P4 synthetic outputs
for both exercise bindings. They validate examples and reject incompatible
versions, frame mappings, paths, bindings and review commands. They do not
establish production authorization, persistence or camera calibration.

## AI-use disclosure

ChatGPT/Codex assisted the source audit, shared models and exports, examples,
tests and documentation. Targeted verification is recorded in
[C0 compatibility and verification](C0_COMPATIBILITY_AND_VERIFICATION.md).
Responsible member Loh Su Ting must personally verify and explain the work
under the lecturer's policy. Course permission and student sign-off remain
unconfirmed.
