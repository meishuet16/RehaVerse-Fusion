# Phase 11A requirement coverage

Local evidence covers isolated behaviour only. Production acceptance remains
separate. The source requirements are `P4_LOH_SU_TING_REQUIREMENTS.md` in the
local requirements package. Historical evidence remains in the earlier reports.

| ID | Local evidence | Remaining acceptance |
|---|---|---|
| P4-F01 | Bound P3/P4 producer and consumer tests for both exercise IDs, masks and versions | Approved live input and P1 binding |
| P4-F02 | `test_phase02_dtw.py` verifies original IDs, path, cost and bounds | Real capture path |
| P4-F03 | `test_phase03_pause.py` and candidate regressions preserve original time and unavailable states | Independent A4 annotation |
| P4-F04 | Replay renderer and shared adapter tests use supplied synthetic projections | Approved projection and actual landmarks |
| P4-F05 | `p4-original-phase06.test.tsx`, playback and phase tests | Real saved replay |
| P4-F06 | Playback controls, keyboard tests and isolated browser checks | Target-device usability |
| P4-F07 | Evidence and shared analysis tests preserve source and unavailable values | P3 live evidence binding |
| P4-F08 | Saved API consumer tests cover identity, revision and reload | Authorized persistence and restart |
| P4-F09 | Review API/domain and frontend tests cover actions and history | Real authorized review transaction |
| P4-F10 | Review service and UI denial tests with isolated adapters | Real access, retention and linked deletion |
| P4-F11 | Replay and review tests cover malformed data, stale responses and failures | Integrated A2 and A7 |
| P4-F12 | Optional 3D remains outside this phase | Conditional P1 work after core gates |
| P4-T01 | Appendix B 61/106 synthetic regression, cost 0 and 1500 ms hold | No camera claim |
| P4-T02 | Pause tests cover jitter, irregular time, gaps and boundaries | Independent annotated A4 input |
| P4-T03 | DTW tests cover unequal lengths, invalid inputs and caps | Local regression only |
| P4-T04 | Replay clock, controls, seek and unmount tests | Real session playback |
| P4-T05 | Ten-run matrix prepared | All ten real runs blocked |
| P4-T06 | Quality and replay fault tests plus A2 scenarios prepared | Integrated camera and fallback faults |
| P4-T07 | Review actions, receipt validation, conflict and retry tests | Authorized persistence and restart |
| P4-T08 | Review boundary tests and opt-in access checks | Real identities and assignment checks |
| P4-T09 | Opt-in disposable deletion check prepared | Real linked DB/cache/export inspection |
| P4-T10 | Malformed replay, missing alignment, stale and API failure tests | Integrated service failures |
| P4-T11 | Keyboard, labels and synthetic viewport checks | Target-laptop timing and independent usability |

See [verification](P4_PHASE11A_VERIFICATION.md) for the actual run and
[acceptance procedure](P4_PHASE11A_ACCEPTANCE_PLAN.md) for remaining gates.
