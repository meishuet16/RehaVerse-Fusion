# Main integration conflict resolution — 17 December 2026

P4 remains **INTEGRATION_PENDING**. This is conflict resolution for teammate
review, not a new development phase or production integration acceptance.

Starting P4 commit: `2c05577`. Incoming main: `5acc22c` (P1 login/sidebar work).
The only merge conflict was `SupervisorWorkspacePage.tsx`: preserve main's
URL-selected tabs together with P4's exported workspace and injected review props.
Update the signed-out regression to use P1's explicit AuthProvider, and add a
regression covering URL-selected review data and switching both workspace tabs.
No pause algorithm, experimental candidate, schema or other owner's implementation
was changed. Incoming main changes are retained.

## Verification

- Frontend `npm test -- --maxWorkers=2`: 25 files, **198 passed**.
- Backend, run from backend: `.venv/Scripts/python -m pytest -q`: **352 passed**.
- Cross-module, from repository root: `backend/.venv/Scripts/python -m pytest tests -q`:
  **9 passed, 2 conditional skips**.
- ML, run from ml: `../backend/.venv/Scripts/python -m pytest -q`:
  **140 passed, 1 research-environment skip**.
- Ruff check passed; Ruff format: **158 files already formatted**.
- Contract schema and synthetic fixture freshness checks passed.
- Frontend lint, typecheck and production build passed.
- Full frontend format check **failed on 59 files** belonging to incoming P1
  shell/auth/styles and existing P2/P3 areas. These files were not reformatted.
  No all-green CI or release readiness claim.
- An initial combined Python invocation from the repository root failed collection
  because ML imports require the ML working directory. The three suites were then
  rerun separately from their documented directories, with the results above.

## Review and remaining gates

GitHub API returned no PR for this P4 branch before publication. No teammate
approval was available. CONTRIBUTING.md requires at least one teammate approval;
the user's previous instruction also requires review before merging into main.
Publish the resolved P4 branch for review; do not bypass that gate with a direct
main push. A draft PR is a review preparation artifact, not approval.

P1's browser demo accounts are not production server authorization or persistence.
All P1/P3 production dependencies and shared decisions in
[P4_STATUS.md](P4_STATUS.md) remain pending. Phase 10.11/10.12 remain stopped.
Preserve all existing evidence and default/experimental pause algorithms.

AI disclosure: Codex assisted conflict inspection, the P4 regression adaptation,
verification and this review record. Responsible member: Loh Su Ting, who must
personally review and explain the contribution under the course AI-use policy.
