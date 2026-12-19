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

Roadmap ZIP SHA-256:
`1ca98ac8fd642374303af0d41bfcbfb50f0cfe7d20664800d8321fb6dcfeecec`.
Fetched `origin/main` remained `411c60821d54d3ffe7b725eccd7043d79fac869c` at this
sequence's initial check; no unreviewed teammate branch was merged.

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
| 02 commit | `7ff7f7f` | 38 replay tests passed; Ruff and schema/fixture checks passed. |
| 03 | Reused hold detector; added actual config snapshot, all-missing unavailable result and boundary/limitation regressions | Targeted replay tests and Ruff before commit. Inclusive min hold 300 ms and max gap 250 ms; actual timestamps without rounding. Slow smooth motion at threshold is a documented false-hold limitation, not calibrated performance. |
| 04 | BLOCKED production adapter; independent handoff completed in Phase 00 and extended here | D-01/D-02/D-03/D-05/D-07 unapproved, P3 producer absent, no P1 authorised reference retrieval. No service/router or shared schema changed. |
| 03 commit | `00ebfcc` | 46 targeted tests passed and Ruff passed. |
| 05 | Independent SVG renderer and dual preview implemented, accepting supplied display coordinates/edge map; no hard-coded skeleton or runtime synthetic session | Renderer tests plus frontend checks before commit. P3 projection/landmark validation and actual team webcam PoC remain BLOCKED. Ordinary MotionMirror no-session flow unchanged. |
| 05 commit | `8bfa215` | Renderer + shell 15 tests passed; lint/types/build passed. Design contribution now in P4_DESIGN_CONTRIBUTION.md (wireframe narrative, algorithms, flow/review diagrams, privacy/evaluation plan). |
| 06 | Pure original-time lookup, one cancellable playback clock, controlled timeline/speed, internal-prop original player | Timestamp/gap/lifecycle/control tests before commit; no runtime session wiring or new shared data shape. Supplied pause displayed, not recomputed. |
| 06 commit | `eee22be` | 21 renderer/clock/shell tests passed, lint/types/build passed after fixing parameter-property syntax. |
| 07 | Internal aligned player consumes actual Python-generated fixture path, resolves original IDs, preserves repeated pairing and original clocks; evidence/source cards and supplied-difference table | Mapping, mode reset, unavailable/source/XSS tests before commit. Production Analysis adapter, joint highlights and canonical difference plot remain BLOCKED by D-02/D-05/D-07. |
| 07 verification | 24 initial mapping/playback/renderer/shell tests passed; added broken-segment plot and gap cue, 10 focused tests passed; lint/types passed | Display plot uses supplied values only; canonical Analysis adapter still blocked. |
| 08 | Independent injected-provider request lifecycle implemented (abort, race, stale clearing, retry, denied/deleted/malformed states) | Unit tests before commit; no URL/schema/identity chosen. Actual saved-session replay is BLOCKED by P1 domain tables/auth, D-03/D-06/D-07/D-08 and source adapter. |
| 07 commit | `781b89e` | Actual path validated; no clinical or camera inference. |
| 08 verification | 6 request/phase tests passed; frontend lint/types passed | Latest request clears data on selection/failure and ignores stale completion even if the test provider ignores AbortSignal. |
| 09 | Pure review command/event planning and effective-history reducer implemented | Auth-context denial, input validation, append immutability, revision/idempotency planning tests before commit. Real auth/repository/transaction/GET/POST/delete remain BLOCKED. |
| 08 commit | `7d1cffe` | Request lifecycle isolated; no fake API response path. |
| 09 commit | `9bb11d0` | 28 review-domain/existing-contract tests passed; Ruff passed. No persistence/rollback/concurrency claims. |
| 10 | Isolated review panel/queue with supplied props, original/history separation, read-only state, note/correct/dismiss draft, pending/retry/idempotency and conflict handling | UI failure, escaping, double-submit and session/deletion reset tests before commit. Actual authorised queue/API and full source links BLOCKED by P1 auth and D-02/D-07/D-08. |
| 10 commit | `9fc4c92` | 15 review/shell tests passed; lint/types/build passed. |
| 11 | Final available checks executed; QA/acceptance matrix and release blockers written | 96 backend, 39 frontend, 9 cross-module, 9 ML scaffold passed; 2 opt-in live tests skipped. Ruff/format, frontend lint/format/types/build, contract/fixture checks passed. Raw output P4_FINAL_CHECKS.txt. No release tag/PR or actual integrated A1/A7 pass. |
| 12 | Report input, four-speaker 10-minute demo plan, Q&A, rehearsal/submission checklists written | Documentation references actual code/fixture evidence; real release, camera/demo/rehearsal, final slides/PDF and team result inputs remain pending. |
| 13 | SKIPPED | No written team approval or mandatory-core acceptance evidence; no avatar work. |

All code changes were checked before their implementation commit. The only observed
new check failure was Phase 06's TS1294 parameter-property syntax, fixed within
P4 code before progressing; no shared configuration/dependency was weakened.
Final QA used the existing `scripts/test-all.ps1` and separately enforced the first
Ruff native exit (the script's first block otherwise checks only its second command).
No screenshots, clean-machine install, final-branch remote CI or new live smoke run
were claimed. Prior Phase 00 live smoke evidence stays historical and labelled.

Phase 10 does not alter WorkspaceGate, existing SupervisorWorkspacePage or P1
ReferenceApprovalPanel. No fake identity or sample records are bundled into runtime.
Injected submit callback must eventually map through the approved API client; success
is displayed only after it reports committed success. Component tests use synthetic
props only, not A7 evidence. Human note/text escaped by React, no browser storage.

Phase 09 is an internal domain planner, not a safe deployed service. P1 must supply
server-derived context and perform authorisation, revision/idempotency checks and
append in one real transaction. Planner tests do not prove concurrency, rollback,
persistence or A7. It never generates fake auth, writes a database or registers a
router. NOTE/CORRECT/DISMISS validation, plain text and server time/ID inputs are
testable independently; text bounds and command shape are design defaults pending
shared review. Denial occurs before idempotency replay. Originals remain separate.

Phase 08 does not return synthetic data after real failures and stores no poses in
browser storage. The provider and type guard are caller supplied; tests use doubles
only. No replay endpoint is registered; DB restart/permission/deletion acceptance
remains untested and blocked. No routes or apiClient implementation changed.

Phase 07 phase pacing is a display-only 10 path steps/second; it is not recorded
movement timing. Original duration and supplied pause remain visible. The path
validator requires internal version, valid original IDs, endpoints and monotone
nonstationary pairs. No inferred geometry or fake path; unavailable alignment leaves
the original view usable. DifferenceTable provides a keyboard-selectable textual
alternative for externally supplied degree differences. Shared structured source refs
are not invented; EvidencePanel uses isolated presentation props pending an adapter.

Phase 06 retains capture-relative zero (initial gaps stay blank), nearest actual
frame inside a continuous usable interval, earlier on tie. Explicit missing spans
and gaps >250 ms remain blank; a shorter sequence holds its last usable frame with
Finished text. Clock seek is clamped, restart pauses at zero, speed applies only to
wall-time delta, source change creates a fresh clock, cleanup cancels scheduling.
Initial Phase 06 typecheck rejected TypeScript parameter properties under the existing
erasableSyntaxOnly setting. Fixed the class fields rather than changing project
configuration. Added a between-frame speed/pause regression to prevent elapsed-time
loss; relevant checks rerun before commit.

Phase 05 uses an isolated component harness (`npm test -- tests/p4-renderer.test.tsx`).
Synthetic arbitrary joint IDs/coordinates exist only in tests; they are not a new
MediaPipe map, geometry generator or approved capture fixture. Both views use the
same 0..100 display coordinate space, with solid/dashed styles from existing tokens.
No screenshot or actual-camera claim is made. Full playable PoC follows phases 06–07.

Phase 03 callable: `app.replay.angle_pause.measure_angle_holds(samples,
reference_excursions_deg, config)` returns internal `AnglePause` with all intervals,
longest duration, reason, algorithm version and frozen config snapshot. Pass output
to a future reviewed shared adapter; no browser pause algorithm. Empty/malformed
inputs raise, valid all-missing input returns UNAVAILABLE. Missing data conservatively
withholds the whole experiment. The raw Appendix B JSON records 1,500 ms versus a
fixed prior synthetic annotation, signed error 0 ms; this does not replace independently
annotated approved camera trials required for final A4 evidence.

Phase 04 handoff remains actionable: P3 supplies original-time per-side angle samples,
active-side order, geometry/version/profile and explicit frame/mask association;
P1 verifies approved reference revision and authorisation before orchestration.
P4 provides the exact internal functions above and unavailable rules. Review these
internal types as proposals only, then jointly map to approved result/source schemas.

Phase 02 callable: `app.replay.track_alignment.align_tracks(reference, attempt)`;
raw internal callable `app.replay.angle_dtw.align_angles`. Timestamp selection uses
nearest original observation (earlier on tie), sorted unique positions, minimum two
for a long selected track. Complexity: selection O(k log n), DTW O(k*m), at most
90,000 cells. Missing-data handling still awaits production approval; this wrapper
rejects missing/discontinuous tracks rather than fabricating observations. Run
`cd backend; .venv/Scripts/python -m app.replay.angle_experiment` for actual fixture
path/cost/pause output; raw JSON saved in `evidence/P4_APPENDIX_B.json`.

## Queue at start (historical)

02 bounded timestamp-selected DTW; 03 pause boundaries/evidence; 04 approved producer
adapter handoff; 05 renderer and Design; 06 original-time clock/controls; 07 phase
mapping and feedback; 08 persisted replay; 09 review domain; 10 review UI; 11 QA;
12 report/demo; 13 conditional 3D. Each portion is evaluated in order, with blocked
parts carried forward rather than declared complete.

## Consolidated remaining requirements after queue traversal

| Phase | Current completion boundary |
|---|---|
| 00 | Complete audit; C0 approval still pending |
| 01–03 | Internal immutable inputs, DTW and pause implemented/tested; no production adapter or real-camera validation |
| 04 | Proposed handoff complete; approved landmark/quality/reference adapter BLOCKED |
| 05 | Renderer/component PoC and Design input complete; real webcam PoC/visual review pending |
| 06 | Independent original-time clock, controls and gap states complete; session wiring pending |
| 07 | Independent actual-path player, source cards, supplied-value plot/table complete; canonical Analysis/source adapters/joint highlights pending |
| 08 | Request lifecycle complete; authorised saved replay/DB restart/access/deletion integration BLOCKED |
| 09 | Immutable domain planner/history complete; real atomic repository/auth/API BLOCKED |
| 10 | Isolated review queue/forms/history/failure states complete; actual authorised queue and shared source-link adapter BLOCKED |
| 11 | Available regression checks and evidence handoff complete after final verification; actual A1–A8, fresh install, real accessibility/fairness/device evaluation and release approval pending |
| 12 | P4 report input, four-speaker demo/rehearsal/submission plans ready; actual final release/slides/PDF/rehearsal/backup evidence pending |
| 13 | SKIPPED: core acceptance and written team approval absent |

Supporting documents: `P4_QA_AND_RELEASE_STATUS.md`, `P4_REPORT_AND_DEMO_PLAN.md`.
No green unit-test result substitutes for an integrated acceptance run. Planning
checklists retain unchecked items rather than invented outputs. Final user handoff
will give actual last commit and current clean/dirty state.

## Unresolved shared dependencies

### Phase 01 prompt recheck (after queued work)

The user subsequently supplied Phase 01 alone. Starting from `e1d2d3c`, preserved
all existing later-phase work and reused the input layer. Closed specific Phase 01
gaps: stable input error codes, immutable positional-mask conversion, versioned
structural unavailability and P4-only fixture helper/prior annotation tests.
17 new Phase 01 cases plus prior replay regressions: 63 targeted tests passed.
Full check transcript is `evidence/P4_PHASE01_RECHECK.txt`; detailed scope/handoff
is `P4_PHASE01_VERIFICATION.md`. No new algorithm result or shared freeze claimed.
Full rerun: 113 backend, 39 frontend, 9 cross-module, 9 ML passed; 2 opt-in live
tests skipped; lint/format/types/build/schema/fixture checks passed. A new E501
line-length error was formatted and the full suite rerun before commit.

### Phase 02 prompt recheck (after Phase 01 recheck)

Starting clean commit `f3ce409`; scope Phase 02 only. Reused actual DTW recurrence and
timestamp selection. Added frozen configuration snapshot and explicit opt-in unusable
exclusion preserving original omitted IDs/gaps, plus hand-computed path/cap/mapping
regressions. Default strict rejection preserved; no production quality-gate bypass.
DTW-only CLI records actual fixture output and local execution timing with source
hashes, independent of pause implementation. Details: `P4_PHASE02_VERIFICATION.md`;
raw full checks `evidence/P4_PHASE02_RECHECK.txt`. No next phase started.
77 targeted tests passed, including 14 new DTW tests. Full checks: 127 backend,
39 frontend, 9 cross-module and 9 ML passed; 2 opt-in live tests skipped; lint,
format, types, build, schema and fixture checks passed. Self/paused fixture costs
both 0; path 106 pairs. Five actual local runtimes: 8.5977, 8.7620, 8.3086, 8.7400,
8.7321 ms (median 8.7321), including validation/selection, not capture latency.
Initial B008 default-constructor and E501 string lint findings were corrected
before the successful full run. No shared source or configuration changed.

### Phase 03 prompt recheck (after Phase 02 recheck)

Starting clean commit `0caf6c6`; scope Phase 03 only. Reused pause core; added explicit
config version/motion sufficiency settings, canonical duration_ms with legacy alias,
stable earliest-longest tie, partial interval diagnostics across broken observations
with total duration withheld, and an internal track/reference/mask/gate wrapper.
Algorithm bumped to p4-internal-angle-pause-v2; no shared schema/producer approval.
Prior annotation and sensitivity evidence: `evidence/P4_PHASE03_PAUSE_EXPERIMENT.json`;
reference 0 ms, paused 1,500 ms (500–2,000), signed/absolute synthetic error 0 ms,
DTW cost 0. Smooth 5 deg/s falsely flags 600 ms, small jitter flags 400 ms, larger
jitter flags 0 ms: known limitations, no calibration or parameter tuning claimed.
51 pause-focused tests passed (22 new Phase 03 cases). Full checks: 149 backend,
39 frontend, 9 cross-module and 9 ML passed; 2 live tests skipped; lint/format,
types/build/schema/fixtures passed. Two E501 CLI strings corrected before final
run, no configuration weakened. No phase 04 adapter, push or merge. Detailed
handoff: `P4_PHASE03_VERIFICATION.md`; raw checks: `evidence/P4_PHASE03_RECHECK.txt`.

### Phase 05 isolated PoC and Design contribution

Start `3e98ef0`; implementation/tests `69ed5ff`. Reused renderer/players; separate
test-only browser harness uses public angles, actual Phase 02 path and Phase 03 pause.
Arbitrary synthetic drawing is separate from P3 camera geometry. Two new regressions
cover distinct frames, keyboard tabs, original clocks and missing/unavailable states.
P4 footer/canvas/controls support responsive layout; no production route changed.
21 targeted passes; full 149 backend, 41 frontend, 9 cross-module, 9 ML passes,
2 live skips; lint/format/types/build/schema/fixtures and production isolation passed.
Browser original/phase/missing checks and 1280/375 px overflow probes passed; partial
viewport screenshots saved (full-page capture timed out). Expanded Design diagrams,
wireframes, API/role proposal and calibration/retention notes. Details and handoff:
`P4_PHASE05_VERIFICATION.md`; raw checks `evidence/P4_PHASE05_RECHECK.txt`.
P1/P2 handoff prepared locally, not sent. Real webcam, approved P3 map and P1 auth/save
remain blocked; C0 unchanged. No A1/A7/pilot claim, push/merge or next phase.

### Phase 06 original timing playback

Start `dce5ecd`; implementation/tests `461e44f`. Reused existing timestamp lookup,
single clock/hook and dual renderer. Added supplied-backend pause interval validation,
timeline bands/text cues, explicit zero/unavailable distinctions, accessible time
units and caller sourceKey/gap-policy/scheduler props. Test harness maps actual
Phase 03 endpoints; no frontend pause detector or shared adapter added.
20 new cases, 32 targeted passes. Full: 149 backend, 61 frontend, 9 cross-module,
9 ML passes; 2 opt-in live skips. Lint/format/types/build/schema/fixture/isolation
checks passed. Initial jsdom Home simulation failed (native range unsupported);
replaced with focus/change assertions and verified real browser Home/End/Right.
One hook-dependency warning fixed without suppression. 375 px layout fits controls;
actual partial screenshot saved. Details/policy/blockers: `P4_PHASE06_VERIFICATION.md`;
raw full checks: `evidence/P4_PHASE06_RECHECK.txt`. P1 session/auth/source adapter
and P3 geometry/masks/observation approval pending. No A1/A4/A7 final claim, push,
merge, real collection or Phase 07 execution.

### Phase 07 DTW phase, differences and explainable feedback

Start `3e36c18`; implementation/tests `fda2f03`. Reused single clock/renderer/path
mapping; hardened path tuples, sparse IDs and skipped-gap provenance. Bound supplied
differences to actual path IDs/times; selectable signed/absolute plots/tables seek
the active Original/Phase clock. Added typed measured/fuzzy/source display and
controlled Replay/Evidence workspace with identity/gate/error-state protection.
No new geometry/fuzzy/pause algorithm or public adapter. Browser harness stays
test-only; actual synthetic path has 106 zero-degree differences, row 61 source
times 500/2000 ms, original pause 1500 ms. Missing scenario now withholds pause.
25 new cases; 59 targeted passes. Full 149 backend, 86 frontend, 9 cross-module,
9 ML passes; 2 live skips; lint/format/types/build/schema/fixtures/isolation passed.
Initial type errors/helper warning and old broad skeleton-image count corrected.
Browser exposed 375 px overflow (scroll width 493); P4 layout fixed and rechecked
at width 360, internal table scroll. Actual keyboard step selection/source/denied
states and partial screenshots recorded. See `P4_PHASE07_VERIFICATION.md` and
`evidence/P4_PHASE07_RECHECK.txt`. Shared Analysis/source refs, P3 geometry/features,
P1 auth/session and final acceptance remain blocked; no approvals, push/merge,
external handoff, human data or Phase 08 execution claimed.

### Phase 09 review backend and audit

Start `b006602`; implementation/tests `41fbb45`. Actual P1 audit: CurrentActorDep
still comment-only, no session/review route or domain tables; only infrastructure
migration exists. Reused planner, private v2 binding requested/stored analysis and
reference, strict client-field rejection, full immutable history/version checks,
current-authorisation-before-retry, latest valid supersedes and server UTC/UUID plan
helper. Added assigned-supervisor/own-permitted-trainee audit projection omitting
internal identity/key/fingerprint fields. No live service, repository or migration.
39 new cases; 55 review tests passed. Full 188 backend, 86 frontend, 9 cross-module,
9 ML passes; 2 live skips; lint/format/types/build/schema/fixtures passed. Existing
revision/history error expectation refined with a separate true stale-command case.
Competing pure plans intentionally show transaction race remains P1 responsibility.
No actual review SQL persistence/restart/concurrency/rollback/deletion/A7 claimed.
Details: `P4_PHASE09_VERIFICATION.md`; raw `evidence/P4_PHASE09_RECHECK.txt`.
Auth/DTO/visibility/concealment/schema/DB/deletion remain blocked; handoff local only.
No public route, frontend change, push/merge, human data or Phase 10 execution.

### Phase 10 supervisor review UI

Start `2999017`; implementation `272305b`. Extended controlled saved-session queue,
analysis/reference identity checks and replay through public index. P1 approval panel
and actual WorkspaceGate unchanged. Review UI validates matching commit receipts,
preserves retry tokens/drafts, blocks stale submissions, confirms correct/dismiss,
aborts/ignores stale source responses and clears denied/deleted content. Human audit
separate from original/source refs; read-only hides writes. Draft persists across
replay tabs, but no browser storage. Isolated story explicitly simulates outcomes.
18 new cases; 46 targeted passes. Final full 188 backend, 104 frontend, 9 cross-module,
9 ML passes; 2 live skips; lint/format/types/build/schema/fixtures/isolation passed.
Initial validator type annotation fixed; browser narrow queue overflow 409 px fixed
to document width 360 at 375 px. Actual native keyboard/story/read-only observations
and partial screenshots saved. One later Overview test timed out (103 pass/1 fail);
implementation was committed before failure result inspected. Failed transcript
retained, isolated Overview 4 passed and unchanged default full rerun all passed.
Root cause unproven; timing sensitivity remains. No false green or rewritten commit.
Details: `P4_PHASE10_VERIFICATION.md`; raw full checks `evidence/P4_PHASE10_RECHECK.txt`,
failed run `evidence/P4_PHASE10_FAILED_OVERVIEW.txt`. P1 auth/GET/POST/persistence and
final A7 blocked. No real save/reload claim, shared DTO freeze, push/merge, external
handoff, human collection or next-phase execution.

### Phase 04 landmark/C0 follow-up after later independent work

Start `9be7a20`; implementation/tests `f1a8895`. Verified P3 geometry/gate/features
remain README-only and C0 decisions unapproved; no shared landmark generator exists.
Added private angle candidate adapter only: bilateral metadata/reference revision,
both external gates, producer versions and exact received-position mask/original-ID
association validated; existing DTW/pause reused, null/partial failures and config
provenance preserved. No geometry/gate/cadence inference, public adapter or schema
freeze. Test doubles remain in tests. Actual generated typed example uses sparse
IDs, both channels explicitly replicated, 106 DTW pairs/cost 0 and original pause
1500 ms; rejected example null, not zero. 35 new cases; 88 targeted passed. Full
223 backend, 104 frontend, 9 cross-module, 9 ML passed; 2 live skips; lint/format,
types/build/schema/fixtures passed. No failures in this phase. Local P1/P3 handoff,
shared-schema gaps and fixture backlog: `P4_PHASE04_VERIFICATION.md`; raw full checks
`evidence/P4_PHASE04_RECHECK.txt`; actual input/output/hashes in
`evidence/P4_PHASE04_CANDIDATE_EXAMPLE.json`. C0/real PoseSequence/landmark fixtures
and A2/A4 remain blocked. Later work preserved; no other phase, push/merge, shared
change, external message, participant data or approval claimed.

### Shared owner decisions (still pending; unchanged)

D-01 angle/reference producer; D-02 feature/pause/source-ref shapes; D-03 received
positions, sparse IDs, expected slots and quality masks; D-04 lean semantics;
D-05 approved geometry fixtures; D-06 selected-session routing; D-07 schema freeze;
D-08 server actor/assignment/denial/revisions. These remain unapproved. No P4
schema, migration, role bypass, shared fixture edit or independent geometry engine
will substitute for teammates' implementation.

### Phase 08 saved replay integration — independent work, actual integration BLOCKED

12 December 2026; start `56f9b53`; branch `feat/p4-motionmirror-qa`.
`bcf36ae`: private policy validates P1-derived ownership/assignment, saved/eligible
state, analysis/reference/revision and withholds denied bindings; no auth/repository.
`e891ec5`: controlled validated saved-view consumer, shared-client error/envelope
coverage with test doubles, request abort/race/clear/retry and both replay modes.
19 backend / 46 frontend targeted passed (19 new frontend cases). Full two-worker
run: 242 backend, 123 frontend, 9 cross-module, 9 ML passed; 2 live skips; lint/format,
types/build/schema/fixtures passed. Default run failed Overview first-load timeout
(122 passed/1 failed); failure retained, no commit before investigation. MaxWorkers=2
passed without source/config/timeout changes; root cause and default stability remain
unresolved. Initial type errors and overstrong completed-request abort assertions
corrected; pending-request cancellation/late-response guards verified.
Actual server auth/GET, domain DB round trip/restart/refresh/deletion and A1/A7 not
run, blocked on P1 and open D-03/06/07/08/P3 render contract. No public route,
production fake provider, session navigation, shared schema, migration, browser
storage or synthetic fallback. Existing later work preserved; no other phase,
push/merge, external handoff or human collection. Full scope/commands/limitations:
`P4_PHASE08_VERIFICATION.md`; raw success/failure under `evidence/P4_PHASE08_*`.
Documentation/evidence commit follows these implementation commits; its ID is in git
history rather than a self-referential entry. Loh Su Ting's personal verification
and lecturer-policy confirmation remain pending.

### Phase 10.1 — hardening, regression and integration readiness

12 December 2026; reviewed/start 913db0133cfa24ee8fd34522780fde643260b17a;
branch feat/p4-motionmirror-qa, original main foundation 411c608 preserved.
- c96cbb2: scan original timestamp gaps before filtering/downsampling, versioned
  private 250 ms proposal/DTW config v2, explicit PARTIAL coverage and excluded/gap
  IDs, reject incomplete endpoint phase input, consistent original/phase gap bound,
  actual generated private producer/consumer cases and regressions.
- bb00b4f: original-axis differences explicitly labelled DTW-paired, phase semantics,
  null/unavailable values and seek behavior; no P3 geometry duplication.
- 805a397: reduce verified large-table query overhead with unchanged interaction
  assertions; verify committed consumer fixture against actual backend producer.
14 new backend / 12 new frontend regression cases. Appendix B actual 61/106 samples,
raw DTW 0, repeated reference15 mappings 46, original pause 1500 ms. Targeted backend
120 passed before adding artifact-consistency case; temporal frontend 53 passed,
difference subset 37 passed, focused Overview 4 and Phase07 25 passed.
Final full two-worker script: 256 backend, 135 frontend, 9 cross-module, 9 ML passed;
2 opt-in live skips; Ruff lint/format89, types/build/frontendlint/format/schema/
fixtures passed. Separate Ruff checked; native final exit0 inspected before commit.
Initial new regressions 13 failed against old implementation; first full check had
2 obsolete sampling assumptions failing, then corrected with explicit gap rejection
and selection coverage preserved. Raw failures retained. Default frontend baseline
119 pass/4 fail; two repeats before query improvement each133 pass/2 fail; two after
each134 pass/1 fail (Overview only). No timeout/assertion weakening or shared config
change. Profile confirmed query overhead; focused heavy P4 case770ms. Overview root
cause unresolved; async cold-load/resource contention plausible, not established.
First repeat runs overlapped lint/build (documented); final default repeats did not.
No default-CI-green claim. Profiling icon-text lookup initially failed, corrected to
actual aria-label and failure preserved. Existing historical transcripts untouched.
A/B/C/E/F independent work complete; D's shared/P1 default-stability fix blocked on
owner coordination. P1 auth/domainstorage/replay/review API/transactions/deletion,
P3 angles/masks/projection/fuzzy and unapproved D-01–D-08 remain blockers. No real
camera/DB/auth/A1/A4/A7 acceptance, teammate approval, external communication, push,
merge, release, optional3D or next phase. P4 Design material ready for group review;
group PDF/webcam PoC/C0/submission not verified. Updated QA, local consolidated
handoff, contribution/AI ledger. Details: P4_PHASE10_1_VERIFICATION.md. Documentation
commit ID follows in git history. Loh Su Ting must personally verify/explain work
and confirm permitted lecturer AI use; no personal signoff implied.

## Phase 10.2 independent verification

Codex-assisted private ready/incomplete validation (29ad241),8 new regressions,
82 targeted frontend passed; default142 passed/1 Overview failure; two-worker full
256 backend/143 frontend/9 cross/9 ML passed,2 live skips. Real synthetic browser
playback/review/mobile evidence and fresh DTW/pause outputs retained. No real auth,
DB,camera,A1/A4/A7 acceptance or owner approval claimed. Detailed scope/commands/
failures/capture limitations in P4_PHASE10_2_VERIFICATION.md. P1/P3 blockers unchanged;
Design contribution prepared for group review. AI use requires Loh Su Ting personal
verification/explanation and course-policy confirmation. No push/merge/next phase.

## Continued P4 development —13 December2026

Codex assisted main synchronization0276f6b, actual provisional P3/P4 adapter c859fc4,
robustness cfe51d2 and supplied evidence presentation69b311f. Synthetic results,
negative noise/slow-motion findings, baseline environment/format failures and owner
blockers are recorded in P4_CONTINUED_INTEGRATION.md. No other-owner production
edits, clinical claims, real-camera/auth/DB acceptance, push/merge-to-main or3D.
Loh Su Ting must verify/explain work and confirm permitted lecturer AI use.

## Phase10.10 —13 December2026

Codex assisted actual binding/rejection reproduction, private v2-bound orchestration,
canonical source/config/prepared integrity checks and original quality reason propagation.
cfc9978 binding/reasons;0f9ed39 experimental window candidate;8eed833 provenance and
short-hold negative diagnostic. Baseline unchanged. 352 backend/188 two-worker frontend
passed; default/format failures preserved separately. Both exercise enums synthetic
tested; no approved projection/auth/DB/A1/A4/A7 acceptance. Full candidate/dev/heldout/
posthoc input/config/seed/error/coverage/time evidence and individual F01–F12/T01–T11
status in P4_PHASE10_10_VERIFICATION.md/coverage CSV. No clinical claim, teammate
approval, external message, production default change, push/merge or3D. Loh Su Ting
must personally verify/explain contributions and confirm lecturer permitted AI use.

## P4 status transition — 13 December 2026

At the user's explicit instruction, independent work through Phase 10.10 is complete
and P4 is INTEGRATION_PENDING. Preserved implementation baseline4c55d58 and every
existing implementation commit, test and experiment. Documentation-only status and
teammate review packet added; default pause unchanged, experimental candidate retained
for future calibration. No new features/phases, runtime changes or experimental results.
P1/P3 prerequisites/shared decisions and the Phase10.11/10.12 resume gates are in
P4_STATUS.md; review checklist in P4_TEAMMATE_REVIEW.md. No PR submission, external
message, review approval, push or merge claimed. Required teammate review remains
mandatory before main merge. No new test-suite pass claimed: documentation links,
owner scope and preservation checks only. No further independent coding unless a
significant verified defect is discovered. AI-assisted documentation must be personally
verified/explained by Loh Su Ting under the lecturer's permitted-use policy.


## Main conflict resolution — 17 December 2026

Merged incoming main 5acc22c into the P4 branch for review; retained URL tabs and
P4 review injection, adapting regressions to P1's AuthProvider. Verification and
remaining formatting/review blockers: [P4_MAIN_CONFLICT_RESOLUTION.md](P4_MAIN_CONFLICT_RESOLUTION.md).
P4 remains INTEGRATION_PENDING; no new phase, algorithm or production service.
Codex assisted resolution/tests/docs; responsible member Loh Su Ting must verify
and explain this contribution. No teammate approval or main merge claimed.

## Parallel integration handoff

Prepared P1/P3 guides, agent prompts, C0 approval checklist and source inventory
in `8d5d456`. P4 remains INTEGRATION_PENDING. P1 and P3 can reuse the existing
bound adapter within their own modules after the relevant decisions are agreed.
No shared decision was marked approved. No production service or algorithm was
changed. See [verification](../testing/P4_PARALLEL_CONTRACT_VERIFICATION.md) for the 141
backend and 51 frontend targeted passes and synthetic example checks. Full suite
was not rerun. Remaining P4 work is listed in the verification record.

## C0 interface-first handoff

Branch `feat/p4-shared-contract-c0` starts from main `4fd6c55` with the
parallel handoff commits preserved. The only existing issue found was P2's
#1, so the suggested P4 branch name was used. Candidate schemas, examples and
contract tests are isolated from active production contracts. See
[verification](../contracts/C0_COMPATIBILITY_AND_VERIFICATION.md) for results
and [status](P4_STATUS.md) for remaining dependencies.
P4 remains INTEGRATION_PENDING. No owner approval, production integration,
merge or push is claimed.

## Shared contract confirmation and handoff package

The requester confirmed shared v1 as the team integration baseline. The contract,
P1/P3 guides, decision record and phase plan now use that status. Individual
signatures were not supplied. The shared model, schema and TypeScript live in
`contracts/shared/v1/`. Runtime service adoption and owner migrations remain open.
The access policy uses 401 without identity, 404 for concealed resources and 403
for role-gated actions without resource disclosure.

Export freshness, Ruff and 29 contract tests passed. Shared TypeScript compiled.
The handoff ZIP contains the two guides and their supporting contract materials.

## Temporary handoff cleanup

Archived the seven temporary guides, prompts, checklist, README and phase plan
locally before removing them from tracking. Preserved the verification record in
`docs/testing/P4_PARALLEL_CONTRACT_VERIFICATION.md`. The shared contract,
executable schemas, tests, decision record and technical boundaries remain.
Frontend build passed, backend 352 passed, cross-module/contract 29 passed
and 2 conditional live tests skipped. Both schema exports and synthetic fixture
freshness checks passed. No application code changed.

## Session-specific MotionMirror

Replaced the placeholder page with a session-specific replay consumer and
preserved the existing query route. Added the proposed path helper and route
contract tests for P1 coordination. The supervisor continues to use the same
replay workspace. Replay styles now load with the workspace for both entry
points. No shared routing, Sidebar, session page, backend or algorithms changed.

Frontend lint, typecheck and production build passed. Vitest with two workers
passed 212 tests across 26 files. Tests use isolated synthetic fixtures.
Production retrieval, display projection and P1 route/link registration remain
pending. No P1 approval or live access verification is claimed.

## Phase 10.11

Implemented shared-v1 validation and conversion into the existing replay
workspace, preserving original identities, masks, gaps and provenance.
Added bilateral difference display, optional authorised review evidence,
projection version checks and isolated contract tests. The canonical query
route and Sidebar remain unchanged.

Frontend 221 passed, lint, typecheck and build passed. Backend replay 153 passed
and shared contract 20 passed. The synthetic headless layout and keyboard
checks passed. See [verification](P4_PHASE10_11_VERIFICATION.md) for commands,
the corrected regression and outstanding live integration dependencies.
No default pause or experimental algorithm changed.

## Phase 10.12A — 17 December

Added the P4 saved-analysis binding helper in `0946d2c` and the shared API
consumer, page wiring and regression tests in `1af9497`. The frontend suite
passed 243 tests across 28 files, with typecheck, lint, build and validator
freshness passing. Backend replay passed 160 tests, the full backend passed
359 and shared contract tests passed 20. Ruff passed for changed backend files.

P4 remains INTEGRATION_PENDING. P1 authorized retrieval, identity, persistence
and route registration and P1/P3 approved projection remain outstanding.
Test doubles do not establish production acceptance. See
[verification](P4_PHASE10_12A_VERIFICATION.md).

## Phase 10.12B — 17 December

Added the P4 review service boundary and shared-v1 route factory in `21ee349`.
The service reuses the domain planner and audit projection, checks access before
receipt replay, and returns success after the transaction exits. The full
backend suite passed 386 tests, targeted review checks passed 43, and shared
contract checks passed 20. Ruff and shared export checks passed.

P4 remains INTEGRATION_PENDING. P1 must provide the real authorized transaction,
storage and linked deletion, and register the routes. The concurrency and
rollback checks use isolated doubles. See [verification](P4_PHASE10_12B_VERIFICATION.md).

## Phase 10.12C — supervisor review frontend

`bd2990b` added shared review validation and submission lifecycle handling.
`16f7921` connected the session workspace and added isolated workflow and
browser checks. Frontend 254 tests and backend review 82 tests passed.
Typecheck, lint, build, validator freshness and synthetic browser checks passed.
The browser check exposed and verified a fix for generated validator interop.

P1 authorized session and review routes, supervisor assignment and atomic
persistence, plus the P1/P3 display projection, remain pending. No live
persistence acceptance is claimed. See [verification](P4_PHASE10_12C_VERIFICATION.md).

## Phase 11A — contract regression and acceptance preparation

`1996b89` added actual synthetic P3/P4 producer-to-consumer regression cases
for both exercise IDs. `2f91c6a` added opt-in real-service review, access,
deletion and restart checkpoints, plus the independently annotated pause
record evaluator. No production services or algorithms changed.

Frontend 257 tests and backend 386 tests passed. Root checks passed 34 with
12 live tests skipped. Typecheck, lint, build and schema checks passed. The full
Prettier check failed on 59 existing files outside P4 changes. Appendix B
retained cost 0 and pause 1500 ms. See [verification](P4_PHASE11A_VERIFICATION.md).

A1–A8 final acceptance remains open. P1 authorization, session and review
routes, persistence and linked deletion remain blocked. P1/P3 approved
projection, independent A4 annotation and target-device checks are pending.

## Integration handoff after Phase 11A

Fetched origin/main at `4981e06`; it is an ancestor of the current branch.
`4dcb606` corrects the MotionMirror link helper to use the confirmed
`/motion-mirror?sessionId=:id` route. No shared routing or P1 pages changed.

The final frontend run passed 257 tests across 30 files, typecheck, lint,
build and validator freshness. The focused route tests passed 36. Backend
386 passed; root 34 passed with 12 live checks skipped. Shared export and
producer fixture checks passed. The full Prettier check remains blocked by
59 existing files outside these changes.

Temporary discussion and planning documents were archived locally under
`_requirements/p4-archive/through-11a/` with SHA-256 verification. Their
previous tracked versions remain in Git history at `c27e7ef`. See the
[current integration handoff](P4_INTEGRATION_STATUS.md).

## P4 Phase 11B-1 — Frontend navigation

Added saved-session replay links, supervisor standalone navigation and return
links. Capture has no completed save workflow, so its reusable action remains
disabled until a real saved ID is supplied. The existing Sidebar and routes
remain unchanged. See [verification](P4_PHASE11B1_VERIFICATION.md) for
commands, test results and production dependencies.

The final frontend suite passed 266 tests. Typecheck, lint, build and the
isolated Edge navigation run passed. The initial suite had two router-context
failures, resolved by moving the supervisor link into the connected workspace.
P1 session services and P1/P3 approved projection remain pending.

## PR #12 provenance review fix

Required approved recording sources on both sides of saved replay and review.
CAMERA remains unverified and SYNTHETIC remains labelled synthetic. The
backend read and review boundaries enforce the same policy. P1 must supply
server-verified provenance and the real services. P1/P3 projection remains
pending. See [verification](P4_PHASE11B1_VERIFICATION.md) for test results
and the original review finding. No production acceptance is claimed.

## Phase 11B-2 — Real backend integration

Integrated P1 PR #16 revision 5e04264 on a separate branch and added the
transactional SQLite review adapter, gated router and real HTTP/browser tests.
Backend 558, frontend 295 and root 34 passed, with 12 root live checks skipped.
Schema checks, lint, typecheck and build passed. See
[P4_PHASE11B2_REAL_INTEGRATION.md](P4_PHASE11B2_REAL_INTEGRATION.md) and
[the interface proposal](P4_PHASE11B2_INTERFACE_PROPOSAL.md).
Status remains INTEGRATION_PENDING. Trusted provenance, approved projection,
independent attempt cadence and PR #17 remain pending. No human data was used.

## Phase 11B-2 — Upstream refresh

PR #12 and #16 merged into main at 0579c10 during verification. The integration
branch now includes that main revision. PR #17 at 89faee4 is open with changes
requested; its latest hook and auth changes require owner re-review and
Capture integration verification. The P4 integration remains pending.

## Phase 11B-2.2H

Tests at 93fa980 cover revoked assignment, trainee visibility and production
attestation isolation. Backend 560, frontend 295 and root 34 passed with 12
skips. See the updated integration evidence and proposal. Separate research
freeze 59cb8a8 and report 05c7605 retain the production default. Pending
P1/P3 decisions on consent, visibility, projection, timing and incomplete saves.

## PR #41 — consent gate and projection review

Merged main 817a4cd. PR #17 and #45 remain unmerged. Added a default-deny
replay consent gate and fail-closed handling for verifier errors. Expanded
tests for missing, rejected and failed verification and binding mismatch.
See [integration evidence](P4_PHASE11B2_REAL_INTEGRATION.md) and
[integration status](P4_INTEGRATION_STATUS.md). Production acceptance remains pending.
