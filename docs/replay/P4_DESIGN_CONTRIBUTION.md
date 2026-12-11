# P4 Design contribution — replay and human review

12 December 2026. Working input for P1/P2 to integrate into the group Design PDF,
not an approved standalone design or completed team webcam PoC. Source anchors:
Proposal §§2–3, 6–8, Appendix A/B; lecturer §§4–8; requirements v0.2 P4-F01–F11.
Actual commits/results are in `P4_DEVELOPMENT_LOG.md`.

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
seeds. Current internal policy withholds an entire result for missing/gapped data;
final producer/consumer gap policy remains D-03. A frozen config snapshot is returned.

Prior synthetic annotation: ascending 45° hold 500–2000 ms, 1,500 ms. Actual CLI
output and signed error are in `evidence/P4_APPENDIX_B.json`. Independent approved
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

P1/P2 can reproduce: backend `python -m app.replay.angle_experiment`, targeted pytest
and frontend component tests recorded in the cumulative log. No live PoC URL or
screenshots are claimed. A component test harness is currently the reproducible
renderer PoC; full camera-backed PoC requires P1/P3 APIs and permission. AI assistance
and actual contribution are disclosed; human policy verification remains pending.
