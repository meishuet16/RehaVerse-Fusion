# P4 Phase 07 — DTW phase and explainable feedback

12 December 2026. P4-F05–F07/F11, P4-T04/T10. Independent presentation and synthetic
regressions ready for owner review; server Analysis/geometry/source integration
remains blocked. Lecturer instruction/submitted Proposal precede requirements v0.2
and this proposed roadmap. No new model, fuzzy engine or geometry extractor.

## Branch and scope

Branch `feat/p4-motionmirror-qa`, clean start `3e36c18`, previously verified main base
`411c60821d54d3ffe7b725eccd7043d79fac869c`. Implementation/tests: `fda2f03`.
The following docs commit records evidence; use final `git log` for its actual hash.
Existing architecture, UI tokens and owner boundaries preserved. No new branch,
invented issue, push/merge or shared interface approval.

Changed P4 replay components: ComparisonPlayer, OriginalReplayPlayer, DifferencePlot,
EvidencePanel, new ReplayWorkspace; private libraries phaseTimeline/displayFrames/
suppliedPause and new suppliedDifferences; P4 CSS. Tests: new p4-phase07 file,
existing PoC skeleton selector and isolated harness. No backend, shared types/UI,
routes, auth, schema, migration, fixture generator or teammate module changed.
Existing request lifecycle, playback clock/hook, renderer and verified source receipt
were reused. `_requirements` remains ignored, never runtime/test input.

## Actual phase mapping and clock behavior

- Accept only the current **internal** DTW algorithm version, 1–600 pairs, safe
  original integer IDs, valid source observations, matching endpoints, monotonic
  movement and no identical repeated pair. Build ID maps; do not use IDs as offsets.
  Many-to-one/one-to-many reuse of an individual frame is retained.
- Prefix counts inspect received intervals skipped by a path, including unusable
  observations, broken continuity and >250 ms gaps. Also mark a selected timestamp
  jump >250 ms. This is an internal display default awaiting D-03, not a new gate.
  A gap warning and broken difference segment prevent implied continuous motion.
- Same single clock implementation as Original; active mode alone mounts a player.
  Phase display pace is 10 path steps/s, explicitly not exercise elapsed time.
  Scrubber text reports phase percent; each step shows both original timestamps.
  Mode switch stops/unmounts old clock and starts at zero; new sourceKey/arrays/path
  reset phase clock and cancel prior scheduled frame. Tests inject a real controllable
  scheduler, including repeated Play and source changes.
- Phase and Original both validate/display the same supplied pause result; no
  remeasurement from DTW, geometry or chart. Durations remain 2.000/3.500 s for the
  public example, pause 1.500 s. Invalid alignment displays a reason without a phase
  scrubber; valid Original stays explicitly partial, not a complete A1 comparison.

Current shared `AlignmentResult` and reference/feature/source shapes remain DRAFT.
No direct wire adapter was invented. P1/P3 must provide the authorised agreed
AlignmentResult-to-private-PhasePath adapter and geometry/reference revision binding.
The executed Python path in the isolated harness is actual synthetic algorithm output,
not proof of an available server replay endpoint or approved real landmark fixture.

## Supplied differences and evidence

`bindDifferences` checks one row per resolved pair, exact original IDs/timestamps
(1e-6 ms tolerance), finite signed degrees or explicit null. Gap flags propagate;
misaligned/malformed measurements become unavailable. Arrays are not changed.
No angle is derived from skeleton points. Signed = attempt minus paired reference;
absolute = its magnitude. Viewer switches signed/absolute values; Original uses
attempt-original seconds, Phase uses 0–100% phase. Null/gap/large-jump segments break.
Both axes include units; no clinical threshold or cost-derived priority.

Scrollable/collapsible text table provides both original clocks, numeric values,
observation warnings and native keyboard-selectable rows. Selecting a valid row
seeks the same active clock (attempt timestamp in Original; path step in Phase).
Null rows cannot be selected. No anatomical segment is falsely highlighted; approved
channel-to-joint highlighting remains blocked by P3 geometry/representation approval.

EvidencePanel accepts **private presentation entries**, not an independently frozen
Analysis schema. It displays supplied measured values/versions/uncertainty, explicit
unavailable reasons, separate absolute vertical lean and reference-relative lean,
and supplied Low/Medium/High review priority, rule IDs/strength/antecedents/config.
Malformed sources/nonfinite metrics/out-of-range rule strengths are withheld.
Zero values/strengths remain zero, not missing. Human text is escaped by React.

MEASURED/FUZZY_RULE/LEARNED_ESTIMATE/HUMAN_NOTE stay distinct. Learned entries require
both explicit enabled and approved flags plus an actual supplied entry; absent
outputs produce none. These controlled props do not establish a pilot approval.
Structured producer reference descriptors may be displayed with unresolved-source
notice; no resolver guesses IDs, URLs or source schemas. D-02/D-07 resolution is
still blocked. Priority is human review priority, not a safety/recovery score.

## Source lifecycle and gate states

New controlled ReplayWorkspace uses existing Card/Tabs for Replay and Evidence.
No session, loading, rejected, incomplete, malformed, denied, deleted and network
states are explicit. Before rendering either panel it compares selected sourceKey
to the snapshot identity; mismatches display loading with no previous content.
New identity resets panel/player. Rejected/UNASSESSABLE input displays no inferred
feedback/replay. Incomplete analysis is clearly partial. Basic bad presentation
payloads (including missing pause, invalid series/edges) show unavailable.

This is not server auth, capture validation, a fetcher or a shared Analysis parser.
P1 must derive access/status/gate and validate the approved wire payload, not accept
client flags. Existing LatestReplayRequest abort/generation tests still pass. The
ordinary MotionMirror route remains an honest no-session screen; no fake session
or synthetic route has been registered in production.

## Reproduce and actual evidence

From `frontend/`:

```powershell
node node_modules/vite/bin/vite.js --config tests/poc/vite.config.ts
npm test -- tests/p4-phase07.test.tsx tests/p4-phase.test.tsx tests/p4-poc.test.tsx tests/p4-original-phase06.test.tsx tests/p4-playback.test.tsx tests/p4-request.test.ts
```

PoC: <http://127.0.0.1:15175/>. All scenarios are explicitly synthetic. Public
angle fixtures 61/106 and actual Phase 02 path / Phase 03 pause evidence are reused.
Test-only difference arithmetic subtracts those known channels by ID map, never
drawn coordinates. All 106 DTW-paired differences equal 0 degrees for this example;
row 61 pairs reference 500 ms / attempt 2000 ms. This does not imply equivalent
timing or quality: original pause stays 1500 ms. Tests separately use declared
numeric -15/+5/null inputs to verify sign, absolute display and missing segments.

Harness missing-frame scenario now withholds pause and clears endpoints, labelled as
a synthetic unavailable stub. This supersedes Phase 05/06 harness behavior retaining
the independent complete-input duration. It is not a new backend experiment result.
Evidence shows only actual synthetic pause output on complete inputs; no P3 fuzzy,
range/lean, human review or learned output is invented for the browser demo.

25 new Phase 07 cases; **59 targeted tests passed** in six files. Full commands:
separately enforce `backend/.venv/Scripts/ruff check backend scripts tests ml`, then
`scripts/test-all.ps1`. Final transcript: `evidence/P4_PHASE07_RECHECK.txt`.
**149 backend, 86 frontend, 9 cross-module, 9 ML passed; 2 opt-in live smoke skipped.**
Ruff lint/format, frontend lint/format/types/build, schema and fixture checks passed.
Production dist scan for harness title/eyebrow/fixture/syntheticSketch/source-key
markers found no matches. No pinned dependencies changed.

Issues actually found and corrected before final checks: validator/test type errors,
one Fast Refresh helper export warning (helper kept private), old PoC test counting
the new plot as a third skeleton (now checks both labelled skeletons), and browser
narrow table min-content overflow. No config weakening or skipped failing case.

Browser verification: native tab arrows and Enter on Select step 61 produced phase
57.1%, reference 0.500 s / attempt 2.000 s; pause unchanged 1.500 s. Signed/absolute
selector, source evidence and denied scenario visibly verified. At 375 px, initial
page scroll width 493 exposed overflow; fixed P4 Card min-width and SVG sizing.
Recheck: document scroll width 360, card width 312, table viewport about 262.4 with
500 px content scrolling internally. Viewport override reset. Exported partial
viewport captures (capture surface may clip; no full accessibility certification):

- `evidence/P4_PHASE07_DIFFERENCE.jpg` — desktop difference/table before narrow fix;
  desktop behavior unaffected by that width fix.
- `evidence/P4_PHASE07_DIFFERENCE_MOBILE.jpg` — narrow view after fix.
- `evidence/P4_PHASE07_EVIDENCE.jpg` — actual synthetic pause source panel.

## Remaining dependencies and readiness

| Dependency | Owner / pending evidence |
| --- | --- |
| Real AlignmentResult/Analysis, stored revision, authorised selected session | P1/P4 shared adapter approval; D-06/D-07/D-08 |
| Canonical per-pair channels, masks, geometry, measurable joint mapping | P3/P4 D-01/D-03/D-05; no second geometry engine |
| Structured source refs and lean semantics | P1/P3/P4 D-02/D-04/D-07; no automatic resolver yet |
| Actual fuzzy features/rules/priority | P3 producer; only typed display tests so far |
| Optional live-model/pilot result | Owner-approved gate plus actual output; none supplied |
| A1/A4/A7 real saved-session/camera validation | Approved input and integrated APIs absent; not completed by synthetic regressions |

Independent Phase 07 UI/logic ready for review and approved adapter integration.
P1 should supply immutable authorised snapshot/revision keys and gate/status; P3
should publish canonical channels/fixtures/source refs. All C0 decisions remain
unapproved. Next-phase execution not started. No external message, human collection,
push or merge. Loh Su Ting must personally verify/explain disclosed AI-assisted work
and confirm lecturer AI-use policy; no human verification/approval fabricated.
