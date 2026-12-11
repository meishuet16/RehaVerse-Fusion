# P4 Phase 00 baseline and interface handoff

12 December 2026, Asia/Kuala_Lumpur. Owner: Loh Su Ting (P4).
Status: **Phase 00 audit complete; C0 approval and shared integration pending.**
All resolutions below are proposals for review, not frozen interfaces.

## Scope and source authority

This executes the supplied `P4_00_BRANCH_AUDIT_AND_CONTRACT_READINESS.md` text only.
No DTW, pause detector, skeleton playback, review service, authentication, migration,
route or shared schema was implemented or changed. No participant data was collected.
No issue/comment/message/PR was sent, and no branch was pushed or merged.

Read and compared: original lecturer instruction (all sections and tables), submitted
proposal (especially PDF pp. 3–8, 11–12), requirements v0.2 README/AGENTS, shared
specification, shared interface contract, implementation defaults and full P4 file;
the Phase 00 roadmap; repository README, CONTRIBUTING, ownership, requirements audit,
open decisions, authentication/data design, API, fixtures, schemas and current tests.
Original sources remain in ignored `_requirements/source/`; their receipt hashes
are recorded in [the local-package receipt](evidence/P4_00_REQUIREMENTS_RECEIPT.json).
No private source document is included in this commit.

Lecturer instruction and submitted proposal govern the work; v0.2 is a proposed
engineering interpretation, followed by this roadmap. No later approved design
change was found. The instruction's AI-use permission remains subject to actual
course policy; this audit records assistance and does not claim lecturer permission
or completed human verification. P4 must verify and understand the handoff before
using it in assessed work. The current request explicitly permits this audit branch
before C0; the package's general “C0 before branching” wording does not freeze C0.

Source requirements carried forward: O1/O4/O6, A1/A2/A4/A7; P4-F01–F11 and
P4-T01–T11. P4-F12 (3D) remains stretch. This phase audits those dependencies;
it does **not** claim those feature acceptance criteria pass. The core remains two
webcam exercises, simple dual skeleton replay, rules, offline ML and human review.
Watch/live classification are gated; fine-tuning is not mandatory.

## Repository and branch evidence

| Item | Observed result |
|---|---|
| Existing clone | `RehaVerse-Fusion` under the Cognitive Computing Project directory; not reinitialized |
| Origin | `https://github.com/meishuet16/RehaVerse-Fusion.git` |
| Initial state | Clean `main`, tracking `origin/main` |
| Fetch | `git fetch origin` succeeded |
| Verified local main / remote main / branch base | `411c60821d54d3ffe7b725eccd7043d79fac869c` |
| Existing P4 branch | None found locally or among fetched/queried remote heads |
| Issue lookup | Public GitHub open-issues query succeeded; no matching P4/replay/MotionMirror/readiness issue found; no issue created |
| Actual branch | `feat/p4-motionmirror-qa`, created from verified `origin/main` |
| Upstream at creation | Git automatically set `origin/main`; this is a local feature branch, not a remote P4 branch |
| Base CI | [Run 48862151051](https://github.com/meishuet16/RehaVerse-Fusion/actions/runs/48862151051), completed **success**, head exactly the verified base SHA |

Commands: `git remote -v`, `git status --short --branch`, `git branch -a`,
`git log -5 --oneline`, `git fetch origin`, `git rev-parse main`,
`git rev-parse origin/main`, `git ls-remote --heads origin 'feat/*p4*'`,
`git switch -c feat/p4-motionmirror-qa origin/main`, and
`git merge-base HEAD origin/main`. Public GitHub REST reads queried open issues
and main's Actions runs. Remote CI verifies the base, not this unpushed audit commit.
No assumptions were made from the earlier main ZIP snapshot alone.

## Requirements discrepancy and local installation

The existing `docs/REQUIREMENTS_PACKAGE.md` accurately describes the old receipt:
v0.1, eight Markdown files, no manifest. All eight old local hashes matched that
audit. The source PDF and DOCX hashes also matched; originals were retained unchanged.

Installed the actual supplied `RehaVerse_Fusion_Requirements_Package_v0.2.zip`:

- ZIP SHA-256: `d3c0c10d78fda34b68959f5beb4b89094f5302b57da70b6ea2256cd4cf9b4946`.
- 28 archive files, rooted at `RehaVerse_Fusion_Requirements_v0.2/`; root stripped
  into `_requirements/`, preserving all internal relative paths.
- All 27 `PACKAGE_MANIFEST.json` entries matched both archive and extracted bytes.
  The 28th file is the manifest itself; it cannot be its own hash entry.
- Manifest SHA-256: `6b00589d89f1242e789bb5978d7a00011da0df9a8e983f0fc0e1682a9dfc8a7a`.
- Existing local folder backed up outside Git under
  `%LOCALAPPDATA%/RehaVerse/local-backups/requirements-before-p4-20261211T200430Z/`.
- `_requirements/LOCAL_REQUIREMENTS_VERIFICATION.json` retains the local archive
  location, exact backup path, previous hashes and source verification. This is a
  local audit record in addition to the 28 package files and retained source files.
- `git check-ignore` confirms the package and source are ignored;
  `git ls-files _requirements` returns no tracked files. Existing isolation tests pass.

These establish integrity against the supplied manifest, not independent publisher
authenticity: no signed or separately published ZIP digest was supplied. Package
examples are hand-authored synthetic shapes, not algorithm output or clinical data.

**P1 action requested, not performed:** update the shared requirements-audit document
with this second receipt and reconcile affected shared decisions. Historical v0.1
receipt information should remain as history; P4 did not edit that P1 audit or shared
decision log. A v0.2 local install is not automatic approval of v0.2 design defaults.

## Existing P4 foundation and dependencies

| Area inspected | Actual state | P4 implication |
|---|---|---|
| `backend/app/replay/` | README and package marker only; signatures are plans | DTW/pause and replay endpoint do not exist |
| `backend/app/review/` | README and package marker only | No review router, service or persistence |
| `MotionMirrorPage.tsx` | Existing styled page; original/aligned tabs; no session loaded | Reuse page/style and empty states later; tabs alone are not functioning replay |
| `SkeletonViewport.tsx` | Labelled container with optional children; no skeleton renderer | No animation or pose data exists |
| `ReplayTimeline.tsx` | Disabled-by-default controls, static scrubber/time, no handlers | Not a working playback controller; do not enable it without implementation |
| `SupervisorWorkspacePage.tsx` / `ReviewQueuePanel.tsx` | Gate wraps reference/review tabs; queue is an empty state | Reuse shell; do not fake an authenticated reviewer |
| P1 `WorkspaceGate` | Empty role list prevents protected panel mounting | Presentation boundary only, not server authorisation |
| P1 `api/deps.py` / `api/router.py` | Settings/DB dependencies; future actor comment; only health and exercise catalogue registered | No current actor or protected replay/review endpoint |
| P1 DB foundation | Connection/transaction/migration infrastructure; `schema_migrations`, `app_metadata` only | Actors, assignments, sessions, references, analyses, statements, reviews and audit tables await P1 |
| P3 perception | Module skeleton; no approved geometry/quality producer | P4 must request angles/masks/profile, not recreate geometry or gate |
| Shared schema | Pydantic + JSON Schema + manually maintained TypeScript, version 1.0 and `x-status: DRAFT` | Version number is not approval; no unilateral edits |
| Fixtures | Two synthetic ANGLE_SEQUENCE files and SHA manifest | Reusable logic inputs; no complete PoseSequence or approved landmark map yet |

Existing fixture hashes (canonical LF representation checked by current tests):
`angle_reference_61.json` = `5beebf63d77459d24eea830ae8953aec93e5bf4cae20d07b70d66ec02549efb9`;
`angle_paused_106.json` = `1b76c34332fd948d4ee853fc7adcfc3c85088e0e68632062441cc35c3b3408da`.
Generator declares 30 Hz, 61 samples, 0→90→0 in 3° steps; the paused input has 106
samples and 45 extra copies of ascending 45°. Its hold spans 500–2000 ms in the
stored fixture. Existing fixture tests verify the 1.5 s property, **not** an
implemented P4 pause detector or DTW result. No generator or fixture was changed.

## Contract audit: evidence and proposed owner decisions

The shared log still has D-01–D-05 and D-08 OPEN, D-06/D-07 PROPOSED. This P4-local
table does not change those statuses. **No owner has approved these proposals.**

| ID / owners | Gap found | P4 proposal and required handoff |
|---|---|---|
| D-01 P3/P4, P1 caller | Planned `measure_pause(sequence, mask, pause_config)` lacks reference excursion and risks duplicate geometry | P3 produces original timestamped per-side angle samples, valid/missing mapping, first-angle policy and reference excursion summary with versions/active sides. Propose an internal `measure_pause(angle_series, reference_summary, pause_config)` boundary; exact type/signature awaits P3/P1 review. P4 owns timing only. No 128-step ML or DTW-time input. |
| D-02 P1/P3/P4 | Draft wraps scalars in FeatureValue; v0.2 examples use flat values. Missing per-side excursion, reference lean/difference, pause intervals, structured source refs and Analysis status | Agree one representation, null/unavailable invariants and required provenance. Preserve per-side reference/attempt values and dominant deficit side; expose all pause intervals plus longest without duplicating inconsistent durations. Treat illustrative provenance/schema envelope fields separately. P4 supplies cases below; P1 coordinates models/TS/export. |
| D-03 P1/P3/P4 | Received positions, sparse frame IDs and expected slots are conflated. Shared draft proposal says mask indexed by frame_index and infers cadence from median deltas | Propose mask aligned to received-array positions plus explicit original frame-ID mapping; P1/P3 supply expected-slot/gap metadata under approved configured cadence. DTW output maps back to original IDs through retained maps. No indexing a dense list directly with sparse IDs and no unapproved median-gap inference. Missing data is never a hold. |
| D-04 P1/P3/P4 | Phase 0 proposes reference-relative fuzzy lean; v0.2 default uses absolute vertical tilt | Carry v0.2 default `trunk_lean_deg` as absolute; separate `reference_trunk_lean_deg` and `trunk_lean_difference_deg`. Ask owners to reconcile shared names, UI and rule input. Alternative requires explicit versioned rationale; P4 changes neither geometry nor rules. |
| D-05 All; P3 geometry, P4 temporal cases | Existing fixtures are angles only | Request P3 joint IDs/axes/up-vector/camera profile and deterministic known-angle landmark generator. P4 can later add paused/missing variants to approved geometry, P1 reviews shared fixture changes. Include exact-80% fixture large enough for length constraints. |
| D-06 P1/page owners | `/motion-mirror` and `/supervisor` exist without selected-session/deep-link semantics | Keep current routes/styles. Request agreed session/analysis/reference-revision selection contract and reload/error behaviour; do not add shared routes or invent session state. |
| D-07 All, P1 coordinates | JSON export checks Python drift, but TS tests check only schema version and exercise IDs | Request an approved freeze/version/migration and stronger cross-language field/enum/nullability checks when owners change schema. Existing green tests do not prove full TS equivalence. Keep `DRAFT` until actual owner review. |
| D-08 P1/P4 | Auth, assignments, request revision/idempotency and review store do not exist | Request server actor dependency, assigned-resource checks, 401/403-or-404 policy, transaction/revision and Idempotency-Key semantics. Review event is a stored response, not a safe client request schema. P4 must not trust body reviewer IDs, bypass WorkspaceGate, or expose endpoints early. |

Additional cross-cutting gaps for that review: the current validator accepts equal
timestamps (non-decreasing), sparse frame IDs, inconsistent QualityResult counters/
mask/ratio, `UNAVAILABLE` pause with zero duration and negative measured duration.
P1/P3/P4 must choose strict time policy and component invariants. Equal timestamps
cannot be used in velocity division. These observations are not failing regression
tests or permission for P4 to modify the draft.

Read-only validation of all three supplied v0.2 Analysis examples against current
`Analysis.model_validate` rejects them: assessable **21**, unassessable **16**,
incomplete **16** validation errors. These are counts of error entries, not distinct
requirements. See [raw contract observations](evidence/P4_00_CONTRACT_AUDIT.txt).
Categories include unknown diagnostics/status/envelope fields; FeatureValue versus
flat values/nulls; missing lean fields; string versus structured source references;
and fired-rule `rule_id`/antecedent list versus `id`/object/consequent. This is an
expected draft-versus-proposed-example mismatch, not a reason to silently loosen
validation, drop unknown fields or mark the examples approved.

## Questions and contract cases prepared for P1/P3 review

These are review material for the user/team, **not sent externally** and not approved
wire fixtures. Exact JSON names in proposals below remain negotiable.

1. **P3 (D-01/D-05):** can you publish per-side angle samples tied to original
   `frame_index`, timestamp and validity, plus first-angle/reference-excursion and
   pipeline/feature/profile versions? Who defines activity coverage and min valid
   samples? P4 consumes them; P3 remains sole geometry/quality owner.
2. **P1/P3 (D-03):** will mask entries align to received position with an explicit
   frame-ID map? What scheduled cadence/expected-slot data captures a true drop
   versus detected=false, without counting the same slot twice? Define time ties,
   long gaps and denominator before integration.
3. **P1/P3/P4 (D-02/D-04/D-07):** which FeatureValue/flat representation and source
   reference/rule types will be frozen? Keep absolute lean and separate difference.
   How will partial Analysis state agree with Session state and null components?
4. **P1 (D-06/D-08):** what read API selects immutable saved analysis/reference and
   returns authorised replay data? Confirm auth dependency, assignment and denial
   policy, request revision, idempotency, transaction and linked deletion semantics.
5. **P1 coordinator:** please update the shared package receipt and organise affected
   owner review. P2 should review aggregate/evidence and cross-language changes where
   consumed. There is no approval date or reviewer signature to record yet.

| Case | Synthetic input / expected discussion outcome |
|---|---|
| Sparse indexing | Received IDs `[10,12,13]`, times `[0,66.667,100]`, mask `[true,false,true]`, position→ID map `[10,12,13]`; expected slot 11 missing if approved cadence is 30 Hz. Proposed usable/total=2/4, not 2/3. ID 12's explicit failed detection is counted once. A three-element mask cannot be accessed as `mask[13]`. |
| Independent pause timing | Provided angle fixture is annotated in advance with `[500,2000]` ms and 1,500 ms duration; later detector output is compared separately. Missing observations inside an interval must break/withhold a hold, not become zero velocity. No detector written here. |
| Unavailable pause | Conceptual PauseResult has status UNAVAILABLE, null duration/endpoints and reason. Proposed dependent fuzzy priority is null, Analysis incomplete; this cannot be a full saved A1 success. Current schema does not enforce all these relationships. |
| Review correction request | Conceptual body carries action CORRECT, analysis ID, statement ID, note and expected revision; Idempotency-Key header. Server derives reviewer ID/time and checks saved session, assignment and statement membership. Same key/body returns prior committed event; changed body or stale revision conflicts. Schema/header mapping awaits P1. |
| Unauthorised / cross-session review | Unauthenticated caller, trainee writer, unassigned supervisor, forged reviewer, other-session statement, deleted session and concurrent update each need explicit denial/conflict with no record leak or partial write. No endpoint was opened for this audit. |

Reproduce example mismatch locally (audit only; do not add private-package imports
to application/tests/CI). From repository root with backend venv Python:

```python
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path('backend').resolve()))
from pydantic import ValidationError
from app.contracts.models import Analysis
for path in sorted(Path('_requirements/examples').glob('analysis_*.json')):
    try:
        Analysis.model_validate(json.loads(path.read_text(encoding='utf-8')))
        print(path.name, 'accepted')
    except ValidationError as error:
        print(path.name, error.error_count())
        print([(e['loc'], e['type']) for e in error.errors(include_input=False)])
```

The transient local audit also instantiated the four problematic cases described
above against PoseSequence, QualityResult and PauseResult. Output contains error
locations/types, no participant input. No new test dependency was committed.

## Actual baseline verification

Environment: Windows, Python **3.13.14**, Node **24.14.0**, npm **11.9.0**,
Ruff **0.17.7**; existing backend venv/frontend node_modules reused. No dependency
version or package lock changed. Tests ran against application base `411c608`, with
documentation-only audit additions and ignored local package replacement.

| Actual command (repository root unless noted) | Result |
|---|---|
| `backend/.venv/Scripts/ruff check backend scripts tests ml` | Exit 0, separately enforced before test-all |
| `scripts/test-all.ps1` | Returned without exception, final exit 0; constituent results below |
| Ruff check / `ruff format --check backend scripts tests ml` | Pass; 61 files already formatted |
| Backend directory: `.venv/Scripts/python -m pytest` | 34 passed |
| `backend/.venv/Scripts/python scripts/export_contract_schemas.py --check` | Current; no write |
| `backend/.venv/Scripts/python scripts/generate_synthetic_fixtures.py --check` | Current; no write |
| `backend/.venv/Scripts/python -m pytest tests` | 9 passed, 2 live-smoke cases skipped by default |
| ML directory: `../backend/.venv/Scripts/python -m pytest` | 9 passed |
| Frontend: `npm run lint`, `npm run format:check`, `npm run typecheck` | Each passed |
| Frontend: `npm test` | 4 files, 21 tests passed |
| Frontend: `npm run build` | Passed, 2,273 transformed modules |
| Opt-in `python -m pytest tests/integration -ra` | 2 passed, no skips; isolated server targets described below |
| Read-only draft probes | 3 proposed examples rejected; 4 permissive model behaviours observed; evidence above |

The aggregate script checks the final native exit after each step. Its first Python
lint block runs two native commands; a separate Ruff check was enforced to prevent
the formatter's success masking a lint failure. Every step's output was inspected.
Raw command output: [baseline checks](evidence/P4_00_BASELINE_CHECKS.txt) and
[live smoke](evidence/P4_00_LIVE_SMOKE.txt). The 2 initially skipped tests were
subsequently run explicitly, rather than reported as passing from the aggregate.

Live setup: started existing Uvicorn application at `127.0.0.1:18000` with a separate
synthetic/infrastructure-only DB under `%LOCALAPPDATA%/RehaVerse/phase00-smoke/`.
A requested second Vite dev process on 15173 was refused by Vite's project command
lock because an existing dev server was running on 5173. That attempt exited 1;
the existing process was left untouched and the lock was not bypassed. Used the
already-built production preview instead:

```powershell
# Backend directory; separate terminal
$env:REHAVERSE_DATABASE_PATH = Join-Path $env:LOCALAPPDATA 'RehaVerse/phase00-smoke/p4-isolated.db'
& .venv/Scripts/python -m uvicorn app.main:app --host 127.0.0.1 --port 18000
# Frontend directory; separate terminal
$env:VITE_BACKEND_URL = 'http://127.0.0.1:18000'
npm run preview -- --host 127.0.0.1 --port 15173
# Repository root; test terminal
$env:REHAVERSE_SMOKE = '1'
$env:REHAVERSE_BACKEND_URL = 'http://127.0.0.1:18000'
$env:REHAVERSE_FRONTEND_URL = 'http://127.0.0.1:15173'
& backend/.venv/Scripts/python -m pytest tests/integration -ra
```

Both audit-owned listeners were stopped after testing; existing 5173 process and
the user's application database were not stopped, reset or migrated. Readiness,
health and the frontend API proxy worked. No fresh browser/visual/a11y audit,
camera/device capture, real authentication/review/deletion or feature acceptance
was performed; shell route behaviour was exercised by existing React tests. No
screenshots were produced. No model training, DTW output, pause detector accuracy
or A1 10-run evidence is claimed. No CI run exists for this unpushed feature branch.

## Readiness, ownership and stop point

| Next activity | Readiness / prerequisite |
|---|---|
| Phase 00 branch/package/baseline audit | Complete, with actual evidence |
| C0 shared contract approval | Pending P1/P3/P4 (and other affected consumers); no invented sign-off |
| Phase 01 internal synthetic PoC | Can be scoped to existing angle inputs and private internal types after the user's next explicit Phase 01 instruction; not started |
| PoseSequence/quality/feature integration | Blocked by D-01–D-05 and D-07 owner decisions and producer fixtures |
| Session-linked MotionMirror | Depends on P1 session/reference read contract and D-06 routing selection |
| Supervisor review persistence/API | Blocked by D-02/D-07/D-08 plus P1 auth, assignments, migrations and transaction contract |
| Presentation/QA | Baseline evidence captured; future demo uses executed results only, not an implemented feature claim |

P4 can later prototype pure angle-sequence alignment/timing using explicitly internal
types without declaring shared interfaces frozen. Shared geometry, gate, schema,
auth, routing, persistence and fixture generator stay with their owners. Owner
review requests above are prepared for the user/team, not sent or accepted.

This phase's tracked changes are this P4 handoff, four audit-evidence files, a P4
contribution entry and an appended AI-use entry. Shared product and decision files
are unchanged. Local commit uses `docs(p4): record development baseline and interface
dependencies`; the actual resulting SHA is recorded in Git and the end-of-phase
chat (no self-referential commit SHA is embedded here). Main remains at the base.
Stop here: no push, PR, merge, shared freeze or Phase 01 implementation.
