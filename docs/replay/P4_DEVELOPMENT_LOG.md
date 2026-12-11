# P4 cumulative development log

Owner: Loh Su Ting. Branch: `feat/p4-motionmirror-qa`. Date: 12 December 2026,
Asia/Kuala_Lumpur. This log tracks real work, including blocked portions; internal
synthetic tests are not clinical, camera, persisted-session or A1/A7 evidence.

## Authority and execution

The user explicitly authorises sequential queued phases and continuing independent
work past blockers, superseding the roadmap's one-phase-per-request stop rule.
The actual roadmap ZIP was found in Downloads and copied into ignored
`_requirements/p4-roadmap/`. No runtime imports it. Lecturer instruction/proposal,
requirements v0.2 and ownership still apply. No push, merge, tag or external message
is performed. Human course-policy confirmation and personal AI-use verification
remain pending; automated verification is not a lecturer approval.

## Earlier verified increments

| Commit | Work | Verification |
|---|---|---|
| `411c608` | Team Phase 0 foundation (base, not P4 contribution) | Base CI success recorded in Phase 00 handoff |
| `44d278b` | Phase 00 branch/package/contract audit | 34 backend, 21 frontend, 9 cross-module, 9 ML; isolated live smoke 2 pass; see P4_00 evidence |
| `dfc987e` | Internal angle DTW/hold PoC | 21 new tests; 55 backend total; existing checks pass; 2 opt-in live tests skipped |

## Sequential execution ledger

Commit references for the current row are supplied by the commit containing that
row; subsequent rows record its SHA, avoiding self-referential invented IDs.

| Phase | Work and status | Verification / remaining dependency |
|---|---|---|
| 01 | Reused immutable AngleSample and existing fixture helper; added internal AngleTrack metadata and position→original-ID mapping | Targeted track/angle tests and Ruff before this commit. Public mask/pose adapter remains D-01/D-03/D-05/D-07 blocked. |
| 01 commit | `fc013c5` | 31 targeted tests passed; Ruff passed. |
| 02 | Reused tested DTW; added deterministic nearest-timestamp selection (≤300 points, endpoints retained, duplicates deduplicated) and compatibility wrapper; source cap 10,000 before selection | Targeted replay tests, schema/fixture checks, Ruff and executed Appendix B CLI before commit; no interpolation or shared contract change. Exact 61/106 regression uses existing uncapped-within-300 function. |

Phase 02 callable: `app.replay.track_alignment.align_tracks(reference, attempt)`;
raw internal callable `app.replay.angle_dtw.align_angles`. Timestamp selection uses
nearest original observation (earlier on tie), sorted unique positions, minimum two
for a long selected track. Complexity: selection O(k log n), DTW O(k*m), at most
90,000 cells. Missing-data handling still awaits production approval; this wrapper
rejects missing/discontinuous tracks rather than fabricating observations. Run
`cd backend; .venv/Scripts/python -m app.replay.angle_experiment` for actual fixture
path/cost/pause output; raw JSON saved in `evidence/P4_APPENDIX_B.json`.

## Remaining queue

02 bounded timestamp-selected DTW; 03 pause boundaries/evidence; 04 approved producer
adapter handoff; 05 renderer and Design; 06 original-time clock/controls; 07 phase
mapping and feedback; 08 persisted replay; 09 review domain; 10 review UI; 11 QA;
12 report/demo; 13 conditional 3D. Each portion is evaluated in order, with blocked
parts carried forward rather than declared complete.

## Unresolved shared dependencies

D-01 angle/reference producer; D-02 feature/pause/source-ref shapes; D-03 received
positions, sparse IDs, expected slots and quality masks; D-04 lean semantics;
D-05 approved geometry fixtures; D-06 selected-session routing; D-07 schema freeze;
D-08 server actor/assignment/denial/revisions. These remain unapproved. No P4
schema, migration, role bypass, shared fixture edit or independent geometry engine
will substitute for teammates' implementation.
