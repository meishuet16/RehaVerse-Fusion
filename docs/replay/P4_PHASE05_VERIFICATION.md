# P4 Phase 05 verification — 12 December 2026

Independent synthetic PoC and Design contribution ready for review. Team webcam
integration remains blocked. Scope: P4-F04/F05/F07/F09, A4/A7 and Design contribution.
No final camera, authorisation, persistence or Watch/pilot acceptance claimed.

## Branch and implementation

Branch `feat/p4-motionmirror-qa`, verified main base
`411c60821d54d3ffe7b725eccd7043d79fac869c`, Phase 05 start `3e98ef0`.
Implementation/test commit: `69ed5ff`. This document belongs to the following docs
commit; `git log -2 --oneline` gives its actual hash. Lecturer instruction and
submitted Proposal precede requirements v0.2 and proposed roadmap. Verified originals
and v0.2 remain git-ignored. Existing later-phase work was preserved and reused;
Phase 04 production adapter readiness is not asserted by this isolated work.

Reused SkeletonRenderer, DualSkeletonPreview, ComparisonPlayer, ReplayTimeline,
shared Card/Tabs/PageHeader/Notice and UI tokens. Added `frontend/tests/poc` as a
separate Vite root and `frontend/tests/p4-poc.test.tsx`. P4 viewport footer keeps
timestamps below canvas; controls wrap and SVG stays inside canvas. No shared
shell/router/config, teammate module, schema, fixture or dependency changed.

## Reproduce and provenance

From `frontend/`, using existing installed dependencies:

```powershell
node node_modules/vite/bin/vite.js --config tests/poc/vite.config.ts
```

Open <http://127.0.0.1:15175/>. Localhost only, strict port 15175; ordinary app
unaffected. No camera, identity/session API or auth bypass. Choose complete,
missing-frame or unavailable-alignment scenario. Seek Original to 1.000 s for distinct
poses; Phase endpoint shows reference 2.000 s / attempt 3.500 s and unchanged 1.500 s
pause. Arrow keys switch focused tabs; native sliders/selects support keyboard use.

Inputs: public `fixtures/synthetic/angle_reference_61.json` and
`angle_paused_106.json`. Actual 106-pair path comes from
`evidence/P4_PHASE02_DTW_EXPERIMENT.json`; actual v2 pause from Phase 03 experiment
JSON (1,500 ms). Existing experiment evidence retains source hashes/config/annotation.
Known angles produce test-only drawing points, arbitrary IDs 0–11, equal synthetic
sides, common 0–100 units and identical view/scale. This is no P3 landmark map or
camera geometry extractor. Source fixture arrays remain unchanged.

Separate angle-algorithm and renderer evidence does not establish approved-landmark
camera replay. Missing display frame 30 at 1,000 ms is explicitly unavailable and
invalidates phase playback. The injected display gap does not recompute the independent
complete-angle pause experiment; its label is not a gap-valid assessment. Absent
alignment shows an alert; Original remains selectable. Ordinary no-session page
remains honest. No `_requirements` runtime/test import.

## Actual verification

Targeted renderer/phase/shell/PoC: 21 tests passed in four files. Full commands:
separately enforce `backend/.venv/Scripts/ruff check backend scripts tests ml`, then
`scripts/test-all.ps1`. Transcript: `evidence/P4_PHASE05_RECHECK.txt`.
149 backend, 41 frontend, 9 cross-module and 9 ML passed; 2 opt-in live smoke skipped.
Ruff check/format, frontend lint/format/types/build, schema and fixture checks passed.
Production `frontend/dist` scan for `Synthetic MotionMirror PoC`, `P4 TEST HARNESS`,
`angle_paused_106`, `syntheticSketch`: no matches. Harness stays outside app src.

Actual browser checks: distinct Original poses at 1.000 s, Phase endpoint clocks,
pause label, missing-frame message and unavailable-alignment alert. DOM layout
probes: viewport 1280 / scroll width 1265; viewport 375 / scroll width 360; no
horizontal document overflow. Narrow panes stack; override reset after verification.
Actual exported viewport captures:

- `evidence/P4_PHASE05_ORIGINAL_DESKTOP.jpg`
- `evidence/P4_PHASE05_PHASE_MOBILE.jpg`

Full-page CDP capture timed out; native viewport captures succeeded. Browser capture
surface clips/scales these images: partial visual evidence, not full-page accessibility
certification. Dimensions/timestamps were separately inspected. No real device,
participant, webcam, saved review or user study executed.

## P1/P2 handoff prepared locally

`P4_DESIGN_CONTRIBUTION.md`: both-mode/failure wireframes, replay flow and review
sequence, DTW recurrence/cap/ties, pause v2 intervals/gap policy, annotation/calibration
plan, unapproved review request/response/role sketch, retention and limitations.
Integrate this concise contribution into group Design PDF, 6–10 pages excluding
references/appendices. Commands/link above ready to share; no external message sent.

| Dependency | Required owner action | Status |
| --- | --- | --- |
| D-01/D-02 | P3 angle/reference producer; P1/P3 feature/pause/source-ref contract | Proposed, unapproved |
| D-03/D-04 | P3 masks, sparse IDs/expected slots and lean semantics | Open |
| D-05 | P3 approved landmark fixture/map/projection/units/mirroring | Blocked; synthetic drawing only |
| D-06/D-07 | P1 selected-session routing and shared schema approval | Blocked |
| D-08 | P1 real actor/assignment/revision/transaction persistence | Blocked |
| Team webcam PoC | P1 assessable and rejected attempt, device/input/result/feedback/replay/save | Not run; APIs/clearance absent |
| A4/A7, shared A1/A2 | Approved annotations, pipeline/auth/persistence/deletion evidence | Final real-input evidence pending |

P1 next: approved capture protocol, one assessable and one rejected attempt, record
actual device/input/status, feedback, replay and save/readback; verify rejected input
does not receive invented results. P3 supplies geometry/quality; P2/P1 integrate
Design and pipeline evidence. No A1 10/10, completed A7 or pilot gate claimed.
Loh Su Ting must personally verify/understand AI-assisted work and confirm lecturer
policy before assessed use. No push, merge, new collection or Phase 06 execution.
