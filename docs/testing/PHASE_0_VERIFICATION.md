# Phase 0 verification

Executed on 12 December 2026, Windows 11, Node 24.14 / npm 11.9, Python 3.13.14.
Only checks that were actually run are marked ✅.

## Automated — `scripts/test-all.ps1` (result: **All checks passed**)

| Check | Command | Result |
|---|---|---|
| Python lint + format | `ruff check .` / `ruff format --check .` | ✅ |
| Backend tests | `backend: pytest` | ✅ 34 passed |
| Contract schema up to date | `python scripts/export_contract_schemas.py --check` | ✅ |
| Synthetic fixtures up to date | `python scripts/generate_synthetic_fixtures.py --check` | ✅ |
| Cross-module tests | `pytest tests` | ✅ 9 passed, 2 skipped (live smoke, opt-in) |
| ML scaffold tests | `ml: pytest` | ✅ 9 passed |
| Frontend lint | `npm run lint` | ✅ |
| Frontend format | `npm run format:check` | ✅ |
| Frontend types | `npm run typecheck` | ✅ |
| Frontend tests | `npm test` | ✅ 4 files, 21 tests |
| Production build | `npm run build` | ✅ 2273 modules |

## Live smoke (manual, servers running locally)

| Check | Result |
|---|---|
| `GET /api/v1/health` | ✅ 200, `X-Request-ID` returned |
| `GET /api/v1/health/ready` | ✅ 200; database, foreign keys, migrations ok |
| `GET /api/v1/exercises` via Vite proxy (:5173) | ✅ two exercises |
| Unknown route | ✅ structured 404 envelope |
| `REHAVERSE_SMOKE=1 pytest tests/integration` | ✅ 2 passed |
| JSON request logs | ✅ observed, no bodies |

## Visual check (in-app browser)

✅ 1440×900: Overview, Exercises (selection + stepper), Motion Mirror, Research Lab,
Supervisor (sign-in gate), Settings. ✅ 375 px: hero layout and drawer navigation.

## Not executed

- GitHub Actions CI (nothing has been pushed).
- Full ML requirements (`ml/requirements.txt`: torch, scikit-learn …) — not installed.
- Real camera / MediaPipe capture — not implemented in Phase 0.
- Automated accessibility audit (axe / Lighthouse) and cross-browser checks.
- Branch protection rules on GitHub.
