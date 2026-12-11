# P4 Phase 06 — original timing playback

12 December 2026. P4-F04–F06 / P4-T04 independent engineering complete for owner
review; approved real-session integration remains blocked. Phase 06 only. Lecturer
instruction/submitted Proposal precede requirements v0.2 and the proposed roadmap.

## Repository and scope

Branch `feat/p4-motionmirror-qa`; clean starting commit `dce5ecd`, verified main base
`411c60821d54d3ffe7b725eccd7043d79fac869c`. Existing Phase 05 PoC and earlier queued
playback modules were reused, not reinitialised. Implementation/tests: `461e44f`.
The following documentation commit records this handoff; final `git log` gives its
actual hash. No issue number invented, fetch/branch recreation or shared freeze.

Changed P4 files: `OriginalReplayPlayer.tsx`, `ReplayTimeline.tsx`,
`lib/originalTimeline.ts` (policy documentation), new `lib/suppliedPause.ts`,
`MotionMirrorPage.css`; test-only `tests/poc/syntheticSketch.ts` and new
`tests/p4-original-phase06.test.tsx`. No router, shared UI/types/schema, auth,
migration, capture/perception/ML module or shared fixture changed. Existing
PlaybackClock/useReplayClock and dual skeleton renderer remain the single reused
implementations; no browser pause detector or extra timer added.

## Timing and controlled playback contract (P4 internal)

- Elapsed origin is capture-relative zero, following draft contract §3. Preserve
  initial gaps: no subtraction of the first received timestamp. Playhead is
  `0..max(last reference tMs, last attempt tMs)`; durations are elapsed from origin,
  not last minus first received sample. The real producer must confirm this at C0.
- Validate immutable series once per source. Timestamps and sparse original IDs
  increase strictly. Binary search compares actual timestamps; original frame IDs
  are not array offsets. Existing phase resolver uses ID maps. Original rendering
  does not require inventing a dense ID sequence.
- Before first observation: blank. Exact usable observation: display it. Between
  observations: choose nearest actual endpoint (ties earlier) only if both usable,
  continuity flag true and gap within policy. Missing/invalid endpoints, broken
  continuity or excessive gap: blank; never infer motion across the gap.
- Internal default max gap is 250 ms; caller can supply `maxObservationGapMs`.
  This is an unapproved display default, not calibrated interpolation or a P3 gate.
  Invalid policy/input produces unavailable replay. D-03 approval still needed.
- At/after each sequence's last timestamp: hold the final received frame only if
  usable, otherwise blank; textual Finished label in either case. Never search
  backward across a missing tail or stretch the shorter recording. Empty sequence
  stays blank, not falsely Finished. One-frame input preserves its initial gap;
  one frame at zero has no playable duration and controls are disabled.
- One cancellable requestAnimationFrame clock uses wall-time delta × speed.
  Pause/speed changes settle elapsed time between callbacks. Seek clamps and resets
  tick origin; seek to end stops; Restart stops and seeks zero; Play at end restarts.
  Allowed speeds: 0.5/1/1.5/2. None alters source timestamps or pause results.
- New arrays, changed source identity/revision (`sourceKey`), gap policy, duration
  or scheduler create a fresh clock at zero. Cleanup cancels prior callback on
  source change/unmount. Caller must supply immutable arrays and change sourceKey
  when switching sessions sharing those arrays. No fake selected session supplied.

## Canonical pause display

Private `SuppliedPause` accepts duration/null, version, optional reason and intervals
with capture-relative `startMs/endMs`. Optional endpoints preserve older internal
callers: positive duration without endpoints explicitly says interval unavailable.
Only the test harness maps actual Phase 03 snake-case experiment fields to this
private view shape. Production wire adapter/authorisation remains P1/P3 dependent.

Validate finite nonnegative duration, nonempty version and ordered nonoverlapping
endpoints within attempt duration. When intervals exist their longest duration
must agree with the supplied aggregate (1e-6 ms numerical tolerance); inconsistent
result becomes unavailable. Null duration always suppresses intervals, including
partial backend diagnostics: no false zero or successful complete overlay.

Zero displays **No qualifying interior pause**. Unavailable includes reason.
Positive intervals display original seconds plus a dashed timeline band and textual
within/outside cue. Current-interval highlighting uses `[start,end)` so at end it
is outside; this display convention does not modify measured duration. Markers use
the common maximum duration, not phase indices. Frontend performs display validation
only: all holds come from backend results. No geometry/quality/hold inference added.

## Actual verification and known test limitation

New file: 20 cases. Targeted command from `frontend/`:

```powershell
npm test -- tests/p4-original-phase06.test.tsx tests/p4-playback.test.tsx tests/p4-poc.test.tsx tests/p4-phase.test.tsx
```

**32 passed**, four files. Cases include 2.0/3.5 s fixture duration, supplied pause
before/at/after endpoints, shorter Finished state, initial and missing gaps, sparse
IDs, exactly 250 versus 251 ms, empty/one-frame input, malformed data, immutable
arrays, no-pause/unavailable/invalid intervals, seek playing/paused, all speeds,
restart, end clamp, no duplicate scheduling and source/unmount cleanup.

First attempt: user-event Home on native range failed because its jsdom selection
implementation does not support that interaction. Corrected test to assert focus
and native change handling; did not claim simulated keyboard success or suppress
an application error. Actual browser native keyboard verified separately below.
One exhaustive-deps warning resolved by retaining the caller sourceKey in memoised
source identity; no rule disabled. Final lint has no warning.

Full `scripts/test-all.ps1`, with the first Ruff check independently enforced:
**149 backend, 61 frontend, 9 cross-module and 9 ML passed**; 2 opt-in live smoke
skipped. Ruff lint/format, frontend lint/format/types/build, contract schema and
synthetic fixture checks passed. Raw output: `evidence/P4_PHASE06_RECHECK.txt`.
Windows/Python 3.13.14; Vite 8.4.2 / Vitest 5.1.2 as actually reported. Production
dist scan for harness title/eyebrow/fixture name/syntheticSketch found no matches.
No installed dependency or pinned version changed.

Actual in-app browser on labelled synthetic harness: Home → 0, End → 3500 and both
Finished; Right at 1000 → 1001 with original nearest sample time 1.000 s. Backend
pause stayed 1.500 s; interval 0.500–2.000 s and active textual cue visible. At
375 px viewport, scroll width 360; all play/restart/slider/speed controls within
viewport, panes stack and controls wrap. Override reset after check. Partial actual
viewport capture: `evidence/P4_PHASE06_PAUSE_MARKERS.jpg`. No real-camera recording,
latency/clinical experiment or full accessibility audit claimed.

PoC: from `frontend/`, run
`node node_modules/vite/bin/vite.js --config tests/poc/vite.config.ts`, open
<http://127.0.0.1:15175/>. Public angle fixtures, arbitrary synthetic drawing IDs
and actual Phase 02/03 evidence remain separate from approved P3 camera geometry.
The harness's injected missing display frame does not recompute the independent
complete-angle pause evidence; see Phase 05 provenance note. Nothing is mounted
as a fake production session.

## Dependencies and stop point

| Item | Owner / status |
| --- | --- |
| Capture-relative origin, observation bounds, positional masks/sparse IDs (D-03) | P1/P3 approval pending; internal policy only |
| Canonical pause wire shape and source/revision mapping (D-01/D-02/D-07) | P1/P3 approval and adapter pending |
| Approved landmark map, projection and real fixture (D-05) | P3 pending; no alternate extractor |
| Authorised saved-session route/revision/identity (D-06/D-08) | P1 pending; no auth/route bypass |
| Real camera A1/A4/A7 and persisted reload evidence | Blocked by approved input and integration; synthetic tests do not complete these |

Independent controlled player is ready for owner review. P1 should supply authorised
immutable source arrays and a session/reference revision key; P3 should confirm
capture origin, usable/continuity flags and observation gap policy. P4 then maps the
agreed canonical pause result without re-detecting it. Existing later-phase code
preserved; no Phase 07 work executed. No push, merge, external handoff message or
human collection. Student must personally verify/understand disclosed AI-assisted
work and confirm lecturer policy before assessed use. No approval fabricated.
