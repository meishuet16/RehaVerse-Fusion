> Current update: Phase10.10 (13 December2026), see [verification](P4_PHASE10_10_VERIFICATION.md) and [individual coverage](P4_PHASE10_10_COVERAGE.csv). Earlier counts, adapter v1 behavior and reports below are historical; bound adapter v2 rejects raw PreparedPair. Default pause remains unchanged. No real acceptance or production readiness implied.

# P4 Design contribution — replay and human review

12 December 2026. Working input for P1/P2 to integrate into the group Design PDF,
not an approved standalone design or completed team webcam PoC. Source anchors:
Proposal §§2–3, 6–8, Appendix A/B; lecturer §§4–8; requirements v0.2 P4-F01–F11.
Actual commits/results are in `P4_DEVELOPMENT_LOG.md`.

Phase 10.1 update: `c96cbb2` source-gap/endpoint hardening, `bb00b4f` DTW-paired
difference semantics, `805a397` query/fixture regressions. Use the
[current integration handoff](P4_INTEGRATION_STATUS.md) and QA totals. Older transcripts remain
historical. P4 material is available for group review, not a group submission/C0 approval.

## MotionMirror layout and data flow

Keep current shell and tokens: Reference and Your movement panes, Original timing /
DTW-aligned phase tabs, play/pause/restart/seek/speed controls, source-labelled
measurements and uncertainty, and assigned supervisor review. Original mode shows
seconds and separate source durations; phase mode shows percent plus both original
timestamps. Rejected/missing data shows explicit unavailable state, never a perfect
pose. Shared routes and session selection are awaiting P1 (D-06).

```mermaid
flowchart LR
    P1[Authorised session and approved reference: P1] --> P3[Angles / masks / profile: P3]
    P3 --> T[Original timestamps and IDs]
    T --> P[Original-time holds: P4]
    T --> D[DTW path: P4]
    P --> F[Fuzzy: P3]
    T --> O[Original-time frame selection]
    D --> A[Phase frame pairing]
    O --> V[Dual skeletons]
    A --> V
    F --> E[Source-labelled evidence]
    P --> E
    V --> R[Human review]
    E --> R
```

Geometry and validity come from P3; P4 does not derive a second pose/quality engine.
The renderer receives projected points and an explicit edge map. Current isolated
tests use arbitrary labelled synthetic display points; approved P3 camera projection
and joint map remain blocked. No hidden local participant/demo records are loaded.

## Algorithms and timing

DTW local cost is mean absolute per-active-side angle difference, in degrees.
`D[i,j] = cost(i,j) + min(D[i-1,j-1], D[i-1,j], D[i,j-1])` with origin 0 and
remaining initial border infinity. Ties choose diagonal, vertical, horizontal.
Backtracking returns original frame IDs; cost/path length is an algorithm distance,
not a quality percentage. Timestamp-nearest selection preserves original endpoints,
deduplicates selected positions and caps each track at 300 points before the matrix
(≤90,000 cells, O(n*m) time/space). Internal input hard cap: 10,000 points.
Appendix B uses all 61/106 samples without resampling. No clock synchronization is
performed. DTW can hide pauses, so pause measurement must be independent.

Hold detection uses actual timestamp differences, supplied side angles and reference
excursions. Median reference-relative progress between 0.1 and 0.9 defines interior;
every active side must move ≤5 deg/s, positive dt≤250 ms, consecutive valid samples.
Contiguous qualifying intervals ≥300 ms are reported with original endpoints;
longest duration is not the sum. These v0.2 defaults are uncalibrated engineering
seeds. Algorithm v2 keeps partial diagnostic intervals but withholds aggregate
`duration_ms` for missing/gapped data (UNAVAILABLE, not zero). Final producer/consumer
gap policy remains D-03. A frozen versioned config snapshot is returned.

Phase 10.1 private gap-v1/DTW-config-v2 checks the ORIGINAL observations before
filtering/selection: delta >250 ms or explicit break splits coverage even when all
producer flags otherwise say continuous. Equality is permitted. Default reject is
unchanged; explicit exclude retains original excluded IDs and gap-before IDs and
classifies coverage PARTIAL even at zero cost. Pause/alignment maximum gap must
agree. Valid dense-source downsampling is not a new source gap. No capture slots,
movement or interpolation is inferred across missing intervals. All settings remain
proposals needing P1/P3 calibration and approval, not clinical thresholds.

Incomplete original endpoint coverage is not display-ready: the candidate reports
PARTIAL/INCOMPLETE and the frontend rejects that phase path. Private interior-gap
inspection stays visibly incomplete; no production partial policy is approved.
The original-time plot displays supplied DTW-paired differences against attempt
timestamps, explicitly not same-time unwarped comparisons. Phase plot uses path
position; neither axis recomputes spatial features or changes pause measurement.

Prior synthetic annotation: ascending 45° hold 500–2000 ms, 1,500 ms. Actual CLI
output and signed error are in `evidence/P4_PHASE03_PAUSE_EXPERIMENT.json`. Independent approved
camera annotations, capture uncertainty and real-world calibration remain absent.
Slow smooth motion at the velocity threshold can be falsely labelled a hold; tests
expose this limitation rather than tuning it away. A4 eventual acceptance is an
independently annotated 1.5 s pause within 1.0–2.0 s, not a synthetic clinical claim.

## Human review proposal (P1/P4 approval pending)

```mermaid
sequenceDiagram
    participant UI as Review UI
    participant Auth as P1 identity and assignment
    participant P4 as Review domain
    participant DB as P1 transaction/repository
    UI->>Auth: authenticated session request
    Auth->>P4: server-derived actor and authorised resource
    P4->>P4: validate saved analysis, statement, revision, plain text
    P4->>DB: append event with idempotency and expected revision
    DB-->>P4: committed immutable event
    P4-->>UI: original plus human event, no mutation of measured output
```

Planned GET/POST `/api/v1/sessions/{id}/reviews` and replay GET require P1 actor,
assignment, migrations and router registration. NOTE may be general; CORRECT/DISMISS
target a statement with explanation. Server generates event IDs/timestamps. Reject
forged identity, unassigned supervisor, trainee writes, other-session statements,
stale revision or conflicting idempotency. Human correction is a separate HUMAN_NOTE,
not model retraining or overwrite. All wire names and text bounds await D-02/D-08.
No protected live endpoint should exist until these dependencies are real.

Deletion must clear linked attempt/analysis/review/cache/export data per P1 protocol;
shared reference survives unrelated session deletion. Raw video remains off by
default. Retention follows eligible withdrawal or within 30 days after assessment,
subject to approved protocol. No patient/minor collection or clinical claims.

## Evaluation and handoff

P4 tests cover numerical examples, timestamps, source IDs, gaps, missing render data,
clock cleanup, repeated DTW mappings, malformed payloads and escaped review text.
A1's actual ten webcam-to-saved-review runs and A7 real auth/persistence/deletion
remain blocked. P3 supplies A3 and P2 supplies A5; Watch/pilot gate evidence is not
invented. Keyboard/mobile/visual checks require actual runnable integrated inputs;
unit render tests alone do not establish accessibility or user effectiveness.

P1/P2 can reproduce the isolated browser PoC from `frontend/` with
`node node_modules/vite/bin/vite.js --config tests/poc/vite.config.ts`, then open
`http://127.0.0.1:15175/`. It reuses existing P4 components and shared tokens without
registering a production route. See `P4_PHASE05_VERIFICATION.md` for actual tests,
source provenance, screenshots and remaining webcam gaps. AI assistance and actual
contribution are disclosed; human policy verification remains pending.

## Wireframes and review contract sketch

```text
Original timing                 | DTW-aligned phase
[Original*] [Phase]              | [Original] [Phase*]
Reference      Your movement    | Reference      Your movement
SVG: supplied  SVG: supplied    | SVG: path[i].r SVG: path[i].a
source seconds source seconds  | source seconds source seconds
durations + original pause      | durations + original pause
Play Restart [seconds] Speed    | Play Restart [phase %] Speed

Missing: affected pane says "Movement frame unavailable"; no fabricated pose.
No alignment: Phase says "Aligned replay unavailable"; Original remains selectable.
No session: existing ordinary page stays empty/disabled until P1 supplies a session.
Narrow viewport: panes stack; timestamps sit below canvas; controls wrap.
```

Proposed wire example only, awaiting D-02/D-08; no endpoint registered:

```json
{"action":"CORRECT","statement_id":"saved-statement-id","text":"Supervisor explanation","expected_revision":3,"idempotency_key":"client-request-id"}
```

Proposed committed response: server event ID, session/statement IDs, server-derived
actor ID/time, action/text, new revision and HUMAN_NOTE provenance. Never accept actor
or role from the body. Draft outcomes: unauthenticated 401; unassigned/trainee write
403; missing resource 404 subject to P1 disclosure policy; stale/conflicting request
409; invalid text/statement 422. Exact shape, text bounds and errors require approval.

| Actor | Read | Append review | Delete/retention |
| --- | --- | --- | --- |
| Trainee | Own authorised session (P1) | No | P1 approved withdrawal flow |
| Assigned supervisor | Assigned saved session (P1) | NOTE/CORRECT/DISMISS, server verified | P1 protocol, no arbitrary purge |
| Unassigned or anonymous | Denied | Denied | Denied |

Before calibration, independently annotate permitted original footage without viewing
detector output: stable interior start/end, ambiguous frames, annotator disagreement
and timestamp uncertainty. Record signed/absolute endpoint and longest-duration error,
false holds on smooth slow motion and missed holds under jitter/missingness. Keep
calibration and held-out evaluation separate; select thresholds only on calibration.
Synthetic zero error is a deterministic regression, not evidence of real performance.

P1/P2 handoff is prepared locally in the Phase 05 verification document for integration
into the group 6–10 page Design PDF, excluding references/appendices. No message sent
or group PDF submission claimed. C0 decisions D-01–D-08 remain open; Watch/pilot
approval and A1/A7 completion remain with the responsible owners and real evidence.

## Phase 10.2 update

See P4_PHASE10_2_VERIFICATION.md and P4_PHASE10_2_REPORT_CONTRIBUTION.md for current
independent evidence. Implementation29ad241; full two-worker256 backend/143 frontend/
9 cross/9 ML passed,2 live skips; default142 pass/1 Overview fail remains open.
Ready now requires complete private replay components; missing parts are incomplete.
Shared decisions and production/A1/A4/A7 blockers remain unapproved/unverified.

## 13 December — continued integration update

P3 is no longer README-only: actual prepare_pair/angle_series/quality/features/
priorities integrated provisionally by P4 (c859fc4). P2 research infrastructure also
merged. See P4_CONTINUED_INTEGRATION.md for current331 backend/188 two-worker frontend,
140ML/9cross passes and3skips. Default frontend187pass/1Overview fail; aggregate
format fails34 teammate files. No all-green claim. P3/P4 synthetic0/1500ms LOW/MEDIUM
and percentile81/74.25/6.75 results are actual, not clinical. Noise misses and slow
motion false pauses retained. Projection/C0/P1auth/domain transactions still blocked.
Actual evidence adapter69b311f, renderer handoff and31 BLOCKED acceptance records
prepared. P1 optional3D ownership subject to team confirmation; P4 adds no3D code.
