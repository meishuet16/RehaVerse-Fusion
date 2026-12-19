# Generative AI use record

Required by the lecturer's instruction (§8): name the tool, purpose, material generated
or transformed, verification performed and the responsible team member. Use is subject
to the lecturer's course policy. Students remain accountable for every submitted
element and must be able to explain it.

| Date | Tool | Purpose | Material generated / transformed | Verification performed | Responsible member |
|---|---|---|---|---|---|
| 24 Nov 2026 (proposal) | ChatGPT (OpenAI) | Proposal revision and reproducibility checks | Draft edits, synthetic Python check, public-data ingestion check | Primary sources checked; Python checks executed (per proposal App. C) | Wong Jia Hui |
| 12 Dec 2026 | Requirements package v0.1 (AI-assisted, per its README) | Translate proposal into engineering requirements | `_requirements/*.md` (local only) | To be verified by each member against I and P | Each member for own file |
| 12 Dec 2026 | Claude Code (Anthropic) | Phase 0 repository foundation | Frontend shell and design system, FastAPI backend, SQLite infrastructure, draft contract models, tests, CI, scripts, docs | Automated: lint, type check, 21 frontend tests, 34 backend tests, 9 cross-module tests, 9 ML tests, production build, live HTTP smoke tests (see `docs/testing/PHASE_0_VERIFICATION.md`). **Human review pending.** | _To be confirmed by the team member who requested it_ |

## P4 Phase 00 — 12 December 2026

| Tool | Purpose | Material generated / transformed | Verification performed | Responsible member |
|---|---|---|---|---|
| ChatGPT / Codex (OpenAI) | P4 branch, baseline and contract readiness audit only | P4 handoff, evidence and contribution log; verified local ignored requirements v0.2 installation; this appended disclosure | Instruction/proposal/requirements/roadmap comparison; 28 package files and 27 manifest hashes checked; Git and base CI verified; existing automated checks and isolated live smoke passed; read-only contract probes recorded; no product functionality changed | Loh Su Ting (P4), task requester; human verification and course-policy confirmation pending |

See [P4 baseline and handoff](replay/P4_BASELINE_AND_HANDOFF.md). Source documents
remain local and ignored. No C0 approval, permitted-use confirmation, signature,
feature acceptance, push, merge or Phase 01 work is implied by this entry.

## P4 independent angle PoC — 12 December 2026

After the user authorised independent work, ChatGPT/Codex (OpenAI) generated the
P4-only internal angle DTW/hold modules, 21 synthetic tests, module documentation
and PoC handoff. Existing fixture inputs, shared contracts and public routes are
unchanged. Verification uses actual automated checks recorded in
`docs/replay/evidence/P4_01_CHECKS.txt`, not clinical or camera validation.
Responsible member: Loh Su Ting (P4); personal verification and course-policy
confirmation remain pending. No shared owner approval, push or merge is implied.

Before submission, each responsible member confirms they reviewed and understand the
listed material, and the team signs the disclosure in each assessed document.

## P4 sequential phase execution — 12 December 2026

### Subsequent Phase 01-only verification

ChatGPT/Codex assisted the user-requested Phase 01 recheck: internal reason codes,
positional mask validation, structural unavailable results, P4 fixture helper and
prior annotations/tests, plus verification/contribution documentation. 17 new cases,
63 targeted passes; full rerun 113 backend, 39 frontend, 9 cross-module and 9 ML
passes, 2 live smoke skips; lint/format/types/build/schema/fixture checks passed.
An E501 was corrected before the final run. No new DTW/pause/UI functionality or
shared contract was added in this recheck. Responsible member Loh Su Ting (P4);
human verification, understanding and actual course-policy confirmation pending.

### Earlier queued-phase execution

User-authorised ChatGPT/Codex (OpenAI) assistance covered P4-only internal metadata,
bounded DTW, pause boundary tests, projected renderer, clock/phase/source components,
injected request lifecycle, pure review planner, isolated review UI, tests and
cumulative Design/QA/report/demo documentation. Actual implementation commits and
tests are in `docs/replay/P4_DEVELOPMENT_LOG.md`; final raw checks are in
`docs/replay/evidence/P4_FINAL_CHECKS.txt`. 96 backend, 39 frontend, 9 cross-module
and 9 ML tests passed; 2 opt-in live smoke tests were skipped. Formatting, lint,
types, build and schema/fixture checks passed. One TypeScript error was fixed in
P4 code before commit. No fabricated experimental results or shared owner approvals.
No shared schema, auth, migration, routing, P3 geometry, dataset or model work was
performed. Responsible member: Loh Su Ting (P4); human verification, understanding
and course-policy confirmation remain pending. No submission signature is implied.

## P4 Phase 02-only verification — 12 December 2026

ChatGPT/Codex assisted reuse/verification of DTW, frozen config provenance, explicit
internal unusable exclusion/gap mapping, DTW-only CLI, tests and evidence/handoff.
77 targeted tests passed (14 new cases); full run 127 backend, 39 frontend,
9 cross-module and 9 ML passed, 2 live smoke skipped; lint/format/types/build and
schema/fixture checks passed. B008/E501 findings fixed before final checks. Actual
fixture output and five local runtimes are recorded with source hashes; no camera,
clinical or real-time claim. No shared API/schema/geometry/gate, pause or UI work.
Responsible member Loh Su Ting (P4); personal verification/understanding and actual
course-policy confirmation pending. No external submission or approval implied.

## P4 Phase 03-only verification — 12 December 2026

ChatGPT/Codex assisted reuse/extension of P4's original-time pause core: canonical
duration, versioned config, gap diagnostics with unavailable totals, proposed
internal reference/mask/gate wrapper, tests, synthetic annotation/sensitivity CLI
and documentation. 51 focused tests passed (22 new); full run 149 backend,
39 frontend, 9 cross-module and 9 ML passed, 2 live smoke skipped. Lint/format,
types/build/schema/fixture checks passed after two E501 string fixes. Evidence is
actual synthetic execution, not real-camera calibration or clinical performance.
No public adapter/schema/gate/fuzzy/UI or external collection added. Responsible
member Loh Su Ting (P4); personal verification/understanding and actual lecturer
AI-policy confirmation remain pending. No signature or approval fabricated.

## P4 Phase 05 — isolated PoC and Design, 12 December 2026

ChatGPT/Codex assisted reuse of P4 renderer/players, a labelled test-only synthetic
browser harness, responsive footer/controls, two regressions and Design/handoff docs.
Implementation/test commit 69ed5ff. 21 targeted tests passed; full 149 backend,
41 frontend, 9 cross-module and 9 ML passed; 2 live smoke skipped. Lint, format,
types, build, schema, fixtures and production-isolation scan passed. Actual browser
original/phase/missing checks and partial screenshots recorded; full-page capture
timed out. No human video, camera evidence, approved P3 geometry, auth/save API or
clinical claim. P1/P2 handoff prepared locally, not sent. Responsible member Loh
Su Ting must personally verify and explain work and confirm lecturer AI-use policy;
no signature, permission or approval fabricated. See P4_PHASE05_VERIFICATION.md.

## P4 Phase 06 — original timing playback, 12 December 2026

ChatGPT/Codex assisted reuse of existing P4 clock/timestamp lookup/renderer, supplied
backend pause interval display validation and bands/text cues, source identity/gap
policy/scheduler props, 20 new regression cases and documentation. Implementation
461e44f. 32 targeted passes; full 149 backend, 61 frontend, 9 cross-module, 9 ML
passes, 2 live smoke skips; lint/format/types/build/schema/fixtures/isolation passed.
Initial native-range Home simulation unsupported in jsdom; corrected focus/change
test and verified Home/End/Right in actual browser. Hook warning fixed without rule
suppression. Actual partial screenshot and 375 px layout check recorded. No browser
pause algorithm, shared contract freeze, human data or fabricated integration gate.
P1/P3 dependencies remain; no push/merge/Phase 07. Responsible member Loh Su Ting
must personally verify/explain and confirm lecturer AI-use policy before assessment.
See docs/replay/P4_PHASE06_VERIFICATION.md; no approval or signature implied.

## P4 Phase 07 — DTW phase and feedback, 12 December 2026

ChatGPT/Codex assisted reuse/hardening of P4 path/clock display, skipped-gap markers,
supplied difference binding/plots/tables, source-labelled measured/fuzzy presentation
and controlled identity/gate/error workspace. Implementation/tests fda2f03. No shared
wire adapter, P3 geometry/fuzzy or browser pause algorithm. 25 new cases, 59 targeted
passes; full 149 backend, 86 frontend, 9 cross-module and 9 ML passes, 2 live skips.
Lint/format/types/build/schema/fixtures/production-isolation passed. Initial type
errors/helper export warning and broad PoC image-count assumption corrected. Actual
browser found narrow overflow; P4 sizing fixed, 375 px recheck scroll width 360.
Actual keyboard row selection gives phase 57.1%, clocks 0.500/2.000 s; synthetic
pause stays 1.500 s. Source/denial checks and partial screenshots recorded. Only
actual synthetic pause shown in demo; fuzzy/lean/range/learned/human inputs in tests
are labelled presentation doubles, not experiment evidence. Shared contracts and
real acceptance blocked. No external message, push/merge, collection or Phase 08.
Responsible member Loh Su Ting must verify/explain and confirm lecturer AI policy;
no signature/approval implied. See docs/replay/P4_PHASE07_VERIFICATION.md.

## P4 Phase 09 — review domain and audit, 12 December 2026

ChatGPT/Codex assisted inspection of actual missing P1 auth/domain DB prerequisites
and reuse/hardening of pure P4 review planner. Private v2 analysis/reference binding,
client identity-field rejection, immutable full-history checks, current-authorisation
before idempotency, supersedes and effective state, UUID/UTC plan helper and filtered
pseudonymous read projection. Implementation/tests 41fbb45. Synthetic contexts only;
no public endpoint, fake repository, production persistence or shared schema freeze.
39 new cases, 55 review tests passed; full 188 backend, 86 frontend, 9 cross-module,
9 ML passed; 2 live smoke skipped. Lint/format/types/build/schema/fixtures passed.
No test failure; refined an existing incomplete-history expected error and added a
true stale-command case. Competing-plan test explicitly demonstrates missing atomic
DB protection, not successful concurrency. Actual SQL restart/rollback/deletion and
A7 blocked on P1. Handoff prepared locally; no message, collection, push/merge or
Phase 10. Responsible member Loh Su Ting must verify/explain work and confirm actual
lecturer policy; no personal verification/signature implied. See Phase 09 handoff.

## P4 Phase 10 — supervisor review UI, 12 December 2026

ChatGPT/Codex assisted extension of P4 controlled queue, metadata/source guards,
public replay reuse, review receipts/confirmation/retry/conflict/cleanup, immutable
original/human history display, readonly refresh, tests and isolated synthetic story.
Implementation 272305b. P1 ReferenceApprovalPanel, WorkspaceGate and shared client/
auth/schema unchanged; actual backend integration blocked. 18 new cases, 46 targeted
passes; final 188 backend, 104 frontend, 9 cross-module, 9 ML passes, 2 live skips;
lint/format/types/build/schema/fixture/isolation passed. Initial type annotation
corrected. Browser found narrow long-label overflow, fixed and rechecked at 375 px
(scroll width 360); simulated NOTE/DISMISS, draft/tab and readonly UI verified.
One Overview timeout occurred after an earlier full pass. Implementation commit was
created before that failure result was inspected; failure preserved, no history
rewrite. Isolated Overview 4 passed and default full rerun passed unchanged. Root
cause not proven; no claim of fixing a P1 defect. Synthetic story identities,
timestamps, receipts and history are test doubles, never real persistence evidence.
No actual sign-in, POST, A7 acceptance, human data, push/merge or next phase. Loh Su
Ting must personally verify/explain and confirm lecturer policy. See Phase 10 handoff.

## P4 Phase 04 — internal candidate/C0 handoff, 12 December 2026

ChatGPT/Codex assisted audit of missing P3 geometry/gate/feature producers and open
C0 decisions; added a P4-private extracted-angle candidate boundary reusing existing
pause/DTW. Exact reference revision, bilateral metadata, producer versions, external
gates and positional mask/original-ID association checked before numeric work.
No landmark extractor, tracking gate, cadence inference or approved wire adapter.
Implementation/tests f1a8895. 35 new cases, 88 targeted passes; full 223 backend,
104 frontend, 9 cross-module, 9 ML passes, 2 live skips; lint/format/types/build,
schema/fixture checks passed. Actual executed typed synthetic inputs/results and
source/fixture hashes recorded; approval/gate facts and equal bilateral channels
are explicitly test doubles, not P3 results or C0 approval. No test/lint failure
in this phase. Shared model/schema/fixture generator, P1/P3 code and frontend
unchanged. Handoff local only, formal integration/A2/A4 blocked. No human data,
external message, push/merge or other phase. Responsible Loh Su Ting must verify,
understand and confirm actual lecturer AI-use policy; no signature implied.
See docs/replay/P4_PHASE04_VERIFICATION.md.

## P4 Phase 08 — saved replay boundary, 12 December 2026

ChatGPT/Codex assisted the prerequisite audit, private P1-fact eligibility policy,
controlled decoded-view validation/consumer, abort/race/errors, tests and local
handoff documentation. Commits bcf36ae/e891ec5; no real auth/service/DB endpoint.
Targeted 19 backend and 46 frontend passed. Full two-worker run: 242 backend,
123 frontend, 9 cross-module, 9 ML passed; 2 live skips; lint/format/types/build/
schema/fixtures passed. Default run's existing Overview timeout (122 pass/1 fail)
is retained; lower worker count passed without changing assertions or timeouts,
root cause unproven. Initial typing errors and completed-vs-pending abort assertions
corrected. Test identities, data and fetch are synthetic doubles, not persistence
or security evidence. Actual saved-session/restart/deletion/A1/A7 remain blocked.
No shared-owner edits, public endpoint, human data, push/merge or external messages.
Loh Su Ting must personally verify/explain the work and confirm the lecturer's AI
policy; no personal verification/signature implied. See Phase 08 verification.

## P4 Phase 10.1 — hardening, 12 December 2026

ChatGPT/Codex assisted source/instruction audit (local PDF/Word reading), gap policy,
endpoint/difference validation, regression tests/query profiling and P1/P3 handoff.
Code/test commits c96cbb2, bb00b4f, 805a397. Only P4 replay production files/tests/docs
changed; shared/P1/P3 files, schemas/migrations, architecture and styling preserved.
14 new backend/12 new frontend cases. Final full with temporary two-worker env:
256 backend,135 frontend,9 cross-module,9 ML passed;2 live skips; Ruff89/lint/format/
types/build/schema/fixture checks passed. Real initial/default/sampling/probe failures
preserved. P4 expensive query lookup reduced with unchanged result assertions and
extra target accessible-name assertion. Two final default repeats each134 pass/1
Overview fail; exact root cause unresolved, not falsely fixed by worker limit.
Appendix B 61/106 samples, rawDTW0, pause1500ms is synthetic regression, not camera
or finalA4 evidence. Producer/fetch/auth facts are test doubles; no actual server
identity/domain persistence/restart/linked deletion/A1/A7 verified. No human data,
clinical/benchmark evidence, shared-contract approval, external message, push/merge,
release or next phase. P4 Design contribution prepared locally, not submitted.
Responsible member Loh Su Ting must personally verify/understand/explain all work
and confirm actual lecturer permission; no personal verification/signature implied.
Exact commands/results/material: docs/replay/P4_PHASE10_1_VERIFICATION.md.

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

Codex assisted merging main 5acc22c into the P4 review branch, preserving URL tabs
and review injection, adapting P4 tests to P1 AuthProvider and documenting actual
verification. Frontend 198, backend 352, cross-module 9 and ML 140 passed; three
conditional skips. Full frontend formatting fails on 59 other-owner files.
See docs/replay/P4_MAIN_CONFLICT_RESOLUTION.md for commands, the corrected initial
ML collection invocation and review blockers. Loh Su Ting must personally verify
and explain the material under the lecturer's AI-use policy. No new phase or
production readiness, teammate approval or main merge is claimed.

## Parallel integration handoff

Codex assisted source inspection, P1/P3 integration guides, agent prompts,
shared decision checklist and verification documentation. Targeted backend
and frontend tests passed 141 and 51 cases respectively. Both documented
synthetic Python examples were executed successfully. No production changes,
new algorithm or approval was introduced. Responsible member Loh Su Ting must
verify and explain the material under the lecturer's AI-use policy.

## C0 interface-first handoff

ChatGPT/Codex assisted the source and requirements audit, isolated Pydantic
candidate, schema and TypeScript export, synthetic examples, compatibility
tests, guides and roadmap. Targeted contract tests passed 29 cases and
frontend tests passed 40 cases. Candidate TypeScript and export checks passed.
Initial mapping and TypeScript invocation failures were corrected. See
[verification](contracts/C0_COMPATIBILITY_AND_VERIFICATION.md). Responsible
member Loh Su Ting must personally verify and explain this work under the
lecturer's AI-use policy. Permission and sign-off are unconfirmed.

## Shared contract confirmation and handoff package

Codex assisted the user-confirmed contract update, guide organization and ZIP preparation. Shared export checks, Ruff, 29 contract tests and TypeScript compilation passed. Loh Su Ting must verify and explain the material under the lecturer's AI-use policy. Individual sign-offs were not supplied.

## Temporary handoff cleanup

Codex assisted document inventory, local preservation, reference updates and cleanup verification. Frontend build, 352 backend and 29 cross-module tests passed, with 2 conditional live skips. Schema and fixture checks passed. Responsible member Loh Su Ting must verify and explain this work under the lecturer's AI-use policy.

## Session-specific MotionMirror

ChatGPT/Codex assisted the P4 page, injected replay consumer, route helpers,
contract tests and integration documentation. Frontend lint, typecheck,
production build and 212 Vitest cases passed with two workers. Test fixtures
are synthetic. P1 routing and live authorization were not verified.
Loh Su Ting must verify and explain the contribution under the lecturer's
AI-use policy.

## P4 Phase 11B-1 — Navigation

ChatGPT/Codex assisted the navigation changes, isolated browser and component
tests, and verification documentation. The frontend suite passed 266 tests,
and typecheck, lint, build and isolated Edge navigation passed. Production
session services and the approved projection remain unavailable. Loh Su Ting
must verify and explain the contribution and confirm the lecturer's AI-use
policy. Personal sign-off has not been recorded.

## Phase 10.11 shared-contract integration

ChatGPT/Codex assisted source inspection, shared-v1 adapter and generated
validation, replay presentation, synthetic contract tests, headless browser
checks and documentation. Frontend 221 tests, backend replay 153 tests and
shared contract 20 tests passed. Lint, typecheck, build and validator freshness
checks passed. The first full frontend run exposed a missing unavailable-value
message, which was corrected before the successful rerun. No live service or
camera validation is claimed. Responsible member Loh Su Ting must verify and
explain the contribution under the lecturer's AI-use policy.

## P4 Phase 10.12A — saved-session consumer

ChatGPT/Codex assisted inspection of the shared API and contracts, the P4
consumer and binding checks, isolated HTTP and policy tests, and documentation.
Frontend 243, backend 359 and shared-contract 20 tests passed. No live service
or persistence acceptance was verified. See
[verification](replay/P4_PHASE10_12A_VERIFICATION.md). Loh Su Ting must verify
and explain the contribution under the lecturer's AI-use policy.

## P4 Phase 10.12B — review service

ChatGPT/Codex assisted the review boundary, typed routes, isolated transaction
tests and documentation. The backend suite passed 386 tests and shared-contract
checks passed 20. Real authorization and persistence acceptance remain pending.
See [verification](replay/P4_PHASE10_12B_VERIFICATION.md). Loh Su Ting must
verify and explain the contribution under the lecturer's AI-use policy.

## P4 Phase 10.12C — supervisor review frontend

ChatGPT/Codex assisted the shared review consumer, workspace integration,
request lifecycle handling, isolated tests, browser checks and documentation.
Frontend 254 and backend review 82 tests passed. Screenshots use synthetic
responses. Real authorization and persistence remain unverified.
Loh Su Ting must verify and explain the contribution under the lecturer's
AI-use policy.

## P4 Phase 11A — contract and acceptance preparation

ChatGPT/Codex assisted the coverage audit, synthetic producer-consumer tests,
opt-in live test preparation, annotation evaluator, records and documentation.
Frontend 257, backend 386 and root 34 tests passed. Twelve live checks were
skipped. Full frontend formatting failed on 59 existing files. The responsible
student Loh Su Ting must verify and explain the work and confirm compliance
with the lecturer's AI-use policy.

## P4 integration handoff and route correction

ChatGPT/Codex assisted the repository and contract audit, corrected the
MotionMirror link helper, updated isolated route tests and consolidated the
handoff. Frontend 257, backend 386 and root 34 tests passed, with 12 live
checks skipped. The full formatting check still reports 59 existing files.
No production authorization, persistence or camera acceptance was verified.
Loh Su Ting must verify and explain the contribution under the lecturer's
AI-use policy.

## P2 Phase A · 17 December 2026

OpenAI Codex assisted Lee Mei Shuet with the post-merge audit, benchmark reader fix,
tests, design and traceability draft. Source comparison and local checks are recorded
in [P2 verification](experiments/p2/VERIFICATION.md). Lee Mei Shuet remains responsible
for course-policy confirmation, verification and explanation before submission.

## P4 PR #12 provenance review fix

ChatGPT/Codex assisted Loh Su Ting with the provenance policy, replay and
review guards, regression tests and documentation. The final local run
passed 282 frontend, 423 backend and 34 root tests with 12 root skips.
Typecheck, lint, build, schema checks and isolated Edge navigation passed.
Loh Su Ting must verify and explain the changes and confirm compliance with
the lecturer's AI-use policy. Personal sign-off has not been recorded.
## P1 backend core — 17 December 2026

Claude Code (Anthropic) assisted Wong Jia Hui with the P1 backend: migrations, local
authentication, reference and session APIs, the analysis orchestrator, save/delete, tests and
documentation. Verification: Ruff, the full backend and cross-module pytest suites, schema and
fixture checks, and a local HTTP run on synthetic inputs; scope and open findings are in
[the P1 contribution note](contributions/P1_BACKEND.md). No camera, participant or clinical
evidence is claimed. Wong Jia Hui must personally review and be able to explain the work
under the lecturer's AI-use policy.

## P4 Phase 11B-2 — Backend integration

ChatGPT/Codex assisted Loh Su Ting with the SQLite review adapter, gated
registration, real HTTP and browser tests, and documentation. Verification
used isolated synthetic fixtures and test-only attestation. The production
provenance verifier and approved projection remain unavailable. See the
Phase 11B-2 integration evidence for commands and limits. Loh Su Ting must
personally verify and explain the work under the lecturer's AI-use policy.

## P4 M6 handoff and integration review

ChatGPT/Codex assisted Loh Su Ting with access regression tests and the
interface proposal. Backend 560 and frontend 295 passed. P1 consent checks
remain outstanding. Student verification and explanation are required.

## P2 Phase B2 · 17 December 2026

OpenAI Codex assisted Lee Mei Shuet with selective data acquisition, local schema
inspection, the m07 archive audit, tests and P2 evidence updates. Checksums, real
structural checks and 170 software tests are recorded in [verification](experiments/p2/VERIFICATION.md).
Student verification and policy confirmation remain pending.

## P4 PR #41 review remediation

ChatGPT/Codex assisted the merge, authorization trace, targeted
regression and verification documentation. Loh Su Ting must verify
and explain the changes under the course AI-use policy.

## P4 PR #41 consent remediation

ChatGPT/Codex assisted the consent gate, regression tests and documentation.
Loh Su Ting must verify and explain the changes under the course AI-use policy.

## P2 · B3 through Phase F and documentation reconciliation · 19 December 2026

OpenAI Codex assisted Lee Mei Shuet with the KIMORE linkage audit, Kinect
reconstruction, held-out training and replay code, cluster evaluation,
publication checks, Research Lab, browser tests and evidence reconciliation.
See the [P2 record](experiments/p2/P2_COMPLETION.md) for source checks, hashes,
local tests, CI and limitations. Only labelled synthetic examples populate
screenshots. Lee Mei Shuet remains responsible for verification, explanation,
licensing and course-policy confirmation before submission.
