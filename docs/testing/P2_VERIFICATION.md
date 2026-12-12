# P2 final verification (Phase 07, 12 Dec 2026)

Branch `feat/p2-ml-research`. `origin/main` was `411c608` and had not advanced, so no merge
from main was needed. Windows 10, CPU only.

**Environments.** `scripts/test-all.*` expects `backend/.venv`, which this checkout does not
have. To avoid a fresh install, the same steps were run individually with an existing virtual
environment built from `backend/requirements-dev.txt` (FastAPI 0.167.0, Pydantic 2.14.4, Ruff).
The ML suite ran once in the full research environment (`ml/.venv`: Python 3.14.3, PyTorch
2.15.0+cpu). That is a superset of CI's lightweight ML job, where PyTorch tests skip.

| Check | Command (from repo root unless noted) | Result |
|---|---|---|
| Python lint | `ruff check backend scripts tests ml` | All checks passed |
| Python format | `ruff format --check backend scripts tests ml` | 115 files already formatted |
| Backend | `cd backend && python -m pytest` | **87 passed** (53 in `test_benchmark_*`) |
| Contract schema | `python scripts/export_contract_schemas.py --check` | exit 0 |
| Synthetic fixtures | `python scripts/generate_synthetic_fixtures.py --check` | exit 0 |
| Cross-module | `python -m pytest tests` | **9 passed, 2 skipped**. The skips are the live-server smoke tests, which need `REHAVERSE_SMOKE=1` and a running server, as in CI. |
| ML, full stack | `cd ml && .venv/Scripts/python -m pytest` | **147 passed**, 0 skipped |
| ML environment | `cd ml && .venv/Scripts/python scripts/env_smoke.py` | Ridge fit and Conv1d forward OK; CUDA unavailable (CPU) |
| Dataset validation | `scripts/p2_dataset.py validate --dataset kimore` / `uiprmd` | exit 2: `KIMORE: ACCESS_PENDING`, `UIPRMD: NOT_FOUND`. No data present, so no counts. |
| Split validation (software) | `make-folds` and `check-folds --dataset synthetic` | `synthetic_dev_subject5fold_v1: valid`. Synthetic only, not a dataset result. |
| Published evidence | `scripts/p2_evaluate.py validate` | `no published runs found` (nothing published) |
| Frontend lint | `npm run lint` | exit 0 |
| Frontend format | `npm run format:check` | Committed (LF) content: all files pass. This Windows checkout uses `core.autocrlf=true`, so running it in the working tree flags CRLF line endings in files P2 never touched. |
| Frontend types | `npm run typecheck` | exit 0 |
| Frontend tests | `npm test` | **59 passed** (36 in `research-lab-*`). See the note below. |
| Frontend build | `npm run build` | Built; the Research Lab chunk is 35.5 kB (11.0 kB gzip) |

**Frontend test note.** In the first consolidated run, 3 of 59 tests failed. Each was a
first-render lookup timing out at Testing Library's 1 s default right after the ML suite. They
were fixed in `fix(p2): resolve confirmed integration and regression blockers` by setting a 5 s
async timeout in the P2 fixture module; no assertion changed. After the fix, 59/59 passed both
on their own and while the full ML suite ran in parallel (147 passed).

## Not run, and why

| Check | Reason |
|---|---|
| Real-data training, evaluation and publication | No dataset obtained; no permission (`permissions.json` empty). Both official hosts were rechecked on 12 Dec 2026 and are unavailable. |
| App-wide endpoint test of `/api/v1/benchmark/runs` | The router is not registered: `backend/app/api/router.py` is P1-owned and unchanged. Endpoints were tested in an isolated app (`test_benchmark_api.py`). `test_benchmark_security.py` confirms the central app still returns 404. |
| Research Lab against the real app with data | Blocked by the two items above. Browser checks in Phase 06 used a local, uncommitted harness serving test-fixture evidence (`TEST-FIXTURE-NOT-REAL`) through the real benchmark router, and they are unchanged by Phase 07. |
| Live smoke (`REHAVERSE_SMOKE=1`) | Pre-existing opt-in test that needs a running server; outside P2 scope. |

## Integrity checks

- The diff against `origin/main` touches only P2-owned paths. It does not touch
  `backend/app/api/router.py`, shared contracts, components, tokens or package manifests.
- There are no ML imports in `backend/app` or `frontend/src`, and `Analysis.learned_result`
  is not set.
- No data, checkpoint, log or image files are tracked. `ml/data/` and `ml/artifacts/` are
  ignored, and no machine paths or secret patterns appear in the diff.
- Every P2 commit is authored by `meishuet16`, with no AI co-author or sign-off trailers.
