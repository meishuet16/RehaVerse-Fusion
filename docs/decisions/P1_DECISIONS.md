# P1 decision log

Decisions owned by P1. Format follows the team decision log template (issue, choice, alternative, evidence, owner, date, approvals).

| ID | Decision | Alternative considered | Evidence | Owner | Date | Approvals |
|---|---|---|---|---|---|---|
| P1-D01 | Keep quality gate defaults: ratio 0.80, visibility 0.5, 250 ms gap, 30 samples (`quality-p3-v0.3-draft`). | Ratio 0.70 or visibility 0.4 | [Synthetic calibration](../experiments/p1/gate-calibration.md): sensitivity check only; ground truth reuses the 0.80 ratio and 250 ms gap, so it does not validate 0.80 over other values. Provisional policy choice pending P3 and real-capture calibration. | P1 | 2026-12-17 | Provisional; pending P3 |
| P1-D02 | Merge backend PR #16 before frontend PR #17, because #17 removes the demo accounts. | Merge together | #17 depends on the real `/auth/*` routes from #16 | P1 | 2026-12-17 | Needs one teammate approval each |
| P1-D03 | Capture page Record step is labelled UI preview only until the capture controller (P1-03) is wired. CameraStage stays mounted from the Camera step through Record. | Hide the Record step | Review feedback on PR #10 | P1 | 2026-12-17 | Pending reviewer |

Open, not yet decided: how a missing frame affects P4 pause (P3, P4), the replay feature flag (P4), and the frame-rate field source (P3).
