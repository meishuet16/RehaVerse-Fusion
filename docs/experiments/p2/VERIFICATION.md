# P2 v0.2 verification · 12 December 2026

Local integration checkpoint on feat/p2-v02-research-completion. Code through 32aab8b,
documentation through 1838a68 and subsequent evidence corrections. The base was 7fdc8ad.
Origin/main subsequently advanced to 4f85d37 via P3 PR #4. No merge or rebase performed.
Local results below cover this branch. GitHub Actions runs separately on the draft PR.

| Area | Commands and environment | Observed result |
|---|---|---|
| ML | ml/.venv Python 3.14.3, CPU PyTorch 2.15.0+cpu, OMP and MKL threads 2, from ml/ run python -m pytest -q -rs | 160 passed, including neural tests |
| Evidence | python scripts/p2_evaluate.py validate from ml/ | Exit 0, no published runs |
| Backend | backend/.venv Python 3.14.3, pinned requirements-dev.txt, from backend/ run python -m pytest -q -rs | 90 passed, including 56 benchmark checks |
| Python style | ruff check backend scripts tests ml and ruff format --check backend scripts tests ml | Passed, 115 files formatted correctly |
| Contracts | python scripts/export_contract_schemas.py --check and python scripts/generate_synthetic_fixtures.py --check | Both current |
| Cross-module | REHAVERSE_SMOKE=1 python -m pytest tests -q with local Uvicorn and Vite on ports 18731 and 18732 | 11 passed including readiness and frontend proxy |
| Frontend | npm run lint, npm run typecheck, npm test, npm run build | Passed, 60 tests in 10 files including keyboard, chart alternatives and dialogs. Vite production build succeeded. |
| Formatting | npm run format:check | Windows auto-CRLF checkout flagged 73 non-P2 files. Fresh LF clone passed after npm ci. No teammate files reformatted. |
| Browser | Headless Chrome via temporary Playwright harness, 1440 × 900 and 390 × 900 | Research Lab showed actual unmounted API state and intercepted empty and SYNTHETIC matrix responses. All six checks had scroll width equal to viewport width. No full accessibility certification. |
| Fresh checkout | Remote single-branch clone 1838a68 with core.autocrlf=false, existing ML interpreter, scripts/p2_dataset.py make-folds and check-folds for synthetic_regression | Valid five-fold split with SHA-256 41eb75ef5ed405a9777a4284fd5b628ed951003151cd7591bd74f5303e8712e0 matching the original. No clean-room torch reinstall or real run. |

Initial pytest temporary-directory permission errors were resolved using a new D: temporary
directory. The old frame-duration test counted one extra interval. The new publication test
first used fewer than the required 100 bootstrap replicates. Corrected tests passed.
The 11 cross-module tests were run with the live servers and were not repeated for documentation.

See [benchmark report](P2_BENCHMARK_REPORT.md) for both SYNTHETIC checks and
[reproduction guide](REPRODUCTION.md) for commands. Software checks cannot validate
real labels, cohort fairness, clinical applicability, pilot deletion, supervision or Watch sync.
No P1 registration, P3 m07 evaluation, P4 acceptance, lecturer clearance or peer sign-off is implied.

## Phase A · 17 December 2026

Base 4981e06, reader change de9af1c. All fixture evidence is SYNTHETIC. Before the fix,
three contradictory score cases failed the new rejection assertions. After the fix all
three and an absent-class case passed. No published runs. No acquisition or training on
participant data. The temporary directory used a writable D: folder after a pytest
permission error. A literal wildcard collected nothing and was replaced by -k benchmark.

| Environment and command | Local result |
|---|---|
| powershell -ExecutionPolicy Bypass -File scripts/test-all.ps1 | Ruff lint and format (160 files), backend 356 passed, schema and fixtures current, cross-module 29 passed and 2 live skips. Stopped with 14 collection errors because backend Python lacks NumPy. |
| backend/.venv from backend, python -m pytest -q tests -k benchmark | 61 passed, included in 356. Real app 404 and readiness 200. |
| backend/.venv from root, python -m pytest tests -q -rs with REHAVERSE_SMOKE=1, Uvicorn 18731 and Vite 18732 on loopback | 31 passed including readiness and proxy, superseding the two skips |
| ml/.venv from ml, OMP and MKL threads 2, python -m pytest -q -rs and python scripts/p2_evaluate.py validate | 160 passed, validator found no published runs |
| frontend, npm run lint, npm run typecheck, npm run test, npm run build | Passed, 198 tests across 25 files including Research Lab |
| frontend, npm run format:check | Windows worktree flagged 131 files. Same check passed on LF git archive of unchanged origin/main frontend using installed Prettier. No frontend edits. |

The monolithic script remains environment-dependent. Separate checks above use the
existing research environment. GitHub CI uses a lightweight ML job without PyTorch.
