<div align="center">

# RehaVerse Fusion

**Explainable motion analysis for rehabilitation exercise practice**

SCSE3103 Cognitive Computing · Semester 1, 2026/2027 · Team **Next Level** · Universiti Teknologi Malaysia

</div>

RehaVerse Fusion helps adult trainees compare a webcam-recorded exercise with a
**supervisor-approved reference movement**. It reports estimated differences in range,
trunk lean and timing, explains where each piece of feedback comes from, replays both
movements side by side in **MotionMirror**, and keeps a supervisor in the loop to
annotate, correct or dismiss automated feedback.

> RehaVerse Fusion is a university prototype. It is **not** a medical device and does
> not diagnose, score recovery or safety, prescribe exercises or adjust intensity.

---

## Current status — Phase 0 (foundation)

| Area | State |
|---|---|
| Application shell, navigation, design system, 7 user-facing pages | ✅ Implemented (pages show honest empty/unavailable states) |
| FastAPI backend, structured errors, request IDs, JSON logs | ✅ Implemented |
| SQLite connection, transactions, foreign keys, migration runner | ✅ Implemented (domain tables deferred to interface freeze) |
| `GET /api/v1/health`, `GET /api/v1/health/ready`, `GET /api/v1/exercises` | ✅ Implemented |
| Shared data contract (Pydantic → JSON Schema → TypeScript) | 🟡 Draft 1.0, **not frozen** |
| Synthetic fixtures (proposal Appendix B angle sequences) | ✅ Implemented; landmark-level fixtures pending |
| Capture, MediaPipe, Quality Gate, features, Mamdani, DTW, pause, replay, review, sessions | ⏳ Not started (owned by team members, see below) |
| ML benchmark (KIMORE / UI-PRMD), 1D CNN | ⏳ Not started — no data downloaded, nothing trained |
| Apple Watch, sensor fusion, live classifier | 🔒 Gated — decision due 21 Dec 2026 |

Verification evidence: [`docs/testing/PHASE_0_VERIFICATION.md`](docs/testing/PHASE_0_VERIFICATION.md).

## Users

- **Trainee** — selects an approved reference, records with a webcam, reviews
  differences and MotionMirror replay, revisits past sessions.
- **Supervisor** — approves reference movements, reviews sessions, inspects feedback
  sources, annotates / corrects / dismisses feedback.
- **Research Lab** (academic) — offline ML benchmark and model comparison, kept
  separate from the trainee workflow.

## Scope

**P0 core (mandatory):** webcam-only recording · Forward Arm Raise and Shoulder
Abduction · approved references · landmark validation and Quality Gate · movement
features · Mamdani fuzzy logic with explainable rules · Dynamic Time Warping ·
original-timing and DTW-aligned replay · dual skeleton MotionMirror · session
persistence · supervisor review · offline ML benchmark with a from-scratch 1D CNN and
baselines · privacy, reliability and human oversight.

**Gated (21 Dec 2026):** Apple Watch capture, watch–camera fusion, live variation classifier.
**Stretch:** dual 3D avatars, frozen MOMENT benchmark, Kinect-to-webcam comparison.
**Excluded:** diagnosis, recovery/safety scoring, automatic prescription or intensity
adjustment, patient testing, hospital records, heart rate, medical-device claims.

## Technology

| Layer | Stack (verified versions) |
|---|---|
| Frontend | React 19.3 · TypeScript 6.0 · Vite 8.4 · React Router 7.18 · Vitest 5.1 · Testing Library · ESLint 10 · Prettier 3.10 |
| Perception (prepared) | `@mediapipe/tasks-vision` 1.3 · Three.js 0.187 (installed, not yet used) |
| Backend | Python 3.13 · FastAPI 0.167 · Starlette 1.10 · Uvicorn 0.56 · Pydantic 2.14 · pydantic-settings 2.16 · SQLite (stdlib) · pytest 9.2 · Ruff 0.17 |
| ML (separate env) | NumPy · SciPy · pandas · scikit-learn · PyTorch (CPU) · Matplotlib — pinned in `ml/requirements.txt`, **not yet installed together** |

Tooling verified with Node.js 24.14, npm 11.9, Python 3.13.14 and Git 2.51 on Windows 11.

## Repository structure

```text
frontend/        React app — app shell (app/), features/<module>/, shared/ design system
backend/         FastAPI app — app/<module>/, migrations/, tests/
ml/              Offline benchmark workspace (P2), separate dependencies
contracts/       Generated JSON Schema of the shared data contract
fixtures/        Shared, labelled synthetic test inputs
tests/           Cross-module contract, integration and acceptance tests
wearable/        Gated Apple Watch workspace (docs only)
docs/            Architecture, API, decisions, privacy, testing, contributions, experiments
scripts/         Setup, dev servers, test-all, schema export, fixture generation
_requirements/   Local-only requirements package (git-ignored)
```

Details: [`docs/architecture/PROJECT_STRUCTURE.md`](docs/architecture/PROJECT_STRUCTURE.md).

## Team

| Member | Lead role | Primary modules |
|---|---|---|
| Wong Jia Hui (P1) | Project coordination & architecture | App shell/routing, capture, sessions, references, SQLite, Quality Gate calibration |
| Lee Mei Shuet (P2) | Data & model evaluation | `ml/`, Research Lab, benchmark API, report integration |
| Christ Ting Shin Ling (P3) | Perception & fuzzy reasoning | MediaPipe, landmark validation, features, Quality Gate, Mamdani, wearable (gated) |
| Loh Su Ting (P4) | Replay & quality assurance | MotionMirror, DTW, pause, review, acceptance tests, demo |

All four members remain jointly responsible for testing, documentation, presenting and
explaining the whole system. Ownership map: [`docs/architecture/MODULE_OWNERSHIP.md`](docs/architecture/MODULE_OWNERSHIP.md).

---

## Getting started

### Prerequisites

- **Node.js ≥ 22** (24 LTS recommended) and npm
- **Python ≥ 3.12** (3.13 recommended)
- Git

### One-step setup

Windows (PowerShell):

```powershell
./scripts/setup.ps1
```

macOS / Linux:

```bash
./scripts/setup.sh
```

This creates `backend/.venv`, installs pinned backend dependencies, applies database
migrations and runs `npm ci` in `frontend/`.

<details>
<summary>Manual setup</summary>

```bash
# Backend
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt   # Windows
# .venv/bin/python -m pip install -r requirements-dev.txt     # macOS / Linux
.venv/Scripts/python -m app.db.migrate                        # initialise SQLite

# Frontend
cd ../frontend
npm ci
```

</details>

### Run the application

Start each in its own terminal:

| | Windows | macOS / Linux | Address |
|---|---|---|---|
| Backend | `./scripts/dev-backend.ps1` | `./scripts/dev-backend.sh` | http://localhost:8000 (API docs: `/api/v1/docs`) |
| Frontend | `./scripts/dev-frontend.ps1` | `./scripts/dev-frontend.sh` | http://localhost:5173 |

The Vite dev server proxies `/api` to the backend, so no CORS setup is needed.
Configuration: `backend/.env.example` and `frontend/.env.example`.

### Database

SQLite file: `backend/var/rehaverse.db` (git-ignored; override with
`REHAVERSE_DATABASE_PATH`). Migrations in `backend/migrations/` are applied
automatically at startup in development, or manually:

```bash
cd backend && .venv/Scripts/python -m app.db.migrate            # apply
cd backend && .venv/Scripts/python -m app.db.migrate --status   # inspect
```

### Tests and checks

Run everything CI runs:

```powershell
./scripts/test-all.ps1      # Windows
```

```bash
./scripts/test-all.sh       # macOS / Linux
```

Individually:

| Check | Command |
|---|---|
| Frontend lint / format / types | `cd frontend && npm run lint && npm run format:check && npm run typecheck` |
| Frontend tests | `cd frontend && npm test` |
| Frontend build | `cd frontend && npm run build` |
| Backend tests | `cd backend && .venv/Scripts/python -m pytest` |
| Python lint | `backend/.venv/Scripts/ruff check backend scripts tests ml` |
| Contract schema up to date | `backend/.venv/Scripts/python scripts/export_contract_schemas.py --check` |
| Cross-module tests | `backend/.venv/Scripts/python -m pytest tests` |
| Live smoke test (servers running) | `REHAVERSE_SMOKE=1 backend/.venv/Scripts/python -m pytest tests/integration` |
| ML tests | `cd ml && python -m pytest` (needs `pytest`) |

On macOS / Linux use `.venv/bin/` instead of `.venv/Scripts/`.

### Troubleshooting

| Symptom | Fix |
|---|---|
| "We couldn't load the exercise list" in the app | The backend is not running on port 8000 — start it, then press *Try again*. |
| `Port 5173 is in use` | Another Vite server is running; stop it (the port is strict so the proxy stays predictable). |
| `/api/v1/health/ready` returns 503 with `migrations: pending` | Run `python -m app.db.migrate` in `backend/`, or keep `REHAVERSE_AUTO_MIGRATE=true`. |
| PowerShell refuses to run scripts | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `npm ci` fails with peer-dependency errors | Use Node ≥ 22 and do not upgrade TypeScript beyond 6.0 until `typescript-eslint` supports it (see ADR-0001). |

## Requirements package

The original requirements package is kept locally in `_requirements/` and is **not
tracked by Git**. See [`docs/REQUIREMENTS_PACKAGE.md`](docs/REQUIREMENTS_PACKAGE.md)
for how to obtain it and its checksums. Nothing in the application depends on it.

## Contributing

Issue-linked branches, pull requests with at least one teammate's approval, `main`
always runnable, weekly contribution logs and AI-use disclosure.
See [`CONTRIBUTING.md`](CONTRIBUTING.md).
