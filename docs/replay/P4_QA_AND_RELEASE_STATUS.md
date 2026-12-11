# P4 QA and release handoff

12 December 2026. Branch `feat/p4-motionmirror-qa`; foundation remains `411c608`.
This is an engineering readiness record, **not** a release approval, tag or completed
end-to-end acceptance claim. The latest local code/commit ledger is in
`P4_DEVELOPMENT_LOG.md`; the final checks transcript is `evidence/P4_FINAL_CHECKS.txt`.

## Acceptance evidence matrix

| Criterion | Actual evidence | Status / missing requirement |
|---|---|---|
| A1 | Existing no-session route tests; P4-only renderer/playback tests | BLOCKED: no approved webcam reference/capture/analysis/save/auth-review workflow; 0 actual A1 runs claimed, not 10/10 |
| A2 | P4 gap, bad path, unavailable result, request failure/abort tests | PARTIAL: P1/P3 camera denial, occlusion, out-of-frame, missing reference/exercise gate and optional fallback integration not available |
| A3 | No P3 experimental evidence supplied | BLOCKED: fired-rule fixtures and held-out raw m07 crisp/fuzzy evaluation belong to P3, no invented metrics |
| A4 | Actual Appendix B DTW 0, measured pause 1,500 ms, prior synthetic annotation 1,500 ms, signed error 0 ms; irregular-time and boundary regressions | SYNTHETIC LOGIC PASS only; independent approved camera annotation, real tracking uncertainty and integrated replay remain pending |
| A5 | No P2 model experiment supplied | BLOCKED: benchmark results/data permissions/splits remain P2 work; no trained-model claims |
| A6 / A8 | Gate decision not supplied | NOT EVALUATED / gate pending; not falsely marked N/A or pass |
| A7 | Internal review planner denial/idempotency/immutability tests; read-only/retry/escaped-text UI tests | BLOCKED final acceptance: actual server identity/assignment, transaction/restart, raw-video default and linked deletion require P1 integration |

## Available reproducible tests

Final run on code commit `9fc4c92` plus documentation-only additions: Python 3.13.14,
Node 24.14.0, npm 11.9.0, Ruff 0.17.7 on Windows. **96 backend + 39 frontend +
9 cross-module + 9 ML scaffold tests passed**; 2 opt-in live tests skipped.
Ruff check/format (73 Python files), frontend lint/format/typecheck/build,
exported schema and shared fixture checks passed. Raw transcript is retained.
`git diff --check` and document-link checks are performed before the final docs commit.

- Backend replay tests: actual synthetic fixture output/path, bounded timestamp
  selection, metadata, pause intervals, missing values and original ID mapping.
- Frontend tests: projected supplied skeletons, clock lifecycle, source reset,
  original/phase pairing, explicit unavailable sources, request races and review form
  behaviour. Tests use synthetic props/providers; none makes production auth claims.
- Review domain: pure commands/events only, no repository, real endpoint or hidden
  migration. Two concurrent planners can propose the same revision; P1's actual
  transaction must serialize/recheck. This remains an integration blocker.
- Existing foundation/schema/fixture/isolation tests, lint, formatting, types and
  build are run as actual commands, with failures fixed before relevant commits.

No new external dependency, dataset, raw recording, patient data, camera permission,
model training or clinical experiment is introduced. Source code/tests/CI do not
import `_requirements/`. There was no clean-machine reinstall, new browser/a11y
audit, real-user study, device benchmark, remote CI for this unpushed branch or
fresh screenshot in this sequence. Do not infer those from React test success.

## Integration handoff and release conditions

P1 supplies server actor/assignment, approved reference/session retrieval and selected
session flow, schema coordination, migrations, transactions and deletion policy.
P3 supplies geometry/profile/feature versions, active-side angles, quality/mask/gap
mapping and shared landmark fixtures. D-01–D-08 are unchanged and unapproved.
P4 internal types are proposals, not a shared wire freeze.

When prerequisites arrive: review producer/consumer mappings; add actual temporary
DB/auth integration tests; wire existing API client and shared route only with owner
coordination; run 10 A1 cases (5/exercise) and actual A2/A4/A7 evidence; collect A3/A5
and gate decisions from owners; rehearse startup from reviewed/tagged release.
P1 coordinates release/tag, teammate PR approval is still required. No tag or PR is
created by this handoff. Optional 3D (Phase 13) is SKIPPED: mandatory core and written
team approval preconditions are absent.
