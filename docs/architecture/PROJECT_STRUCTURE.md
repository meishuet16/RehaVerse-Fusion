# Project structure

Reconciled with the proposed tree in the Shared Interface Contract v0.1 §1.
Routes follow the Phase 0 brief (see decision D-06).

```text
RehaVerse-Fusion/
├── frontend/                         React 19 + TypeScript + Vite
│   ├── src/
│   │   ├── app/                      P1 — shell, routing, providers
│   │   │   ├── layouts/              AppShell (sidebar, mobile drawer), SidebarNav
│   │   │   ├── routes/               AppRoutes (lazy pages), navigation, WorkspaceGate, 404
│   │   │   └── providers/            AppProviders (router; future auth session)
│   │   ├── features/                 one folder per module; public surface = index.ts
│   │   │   ├── overview/             P1 — Overview page
│   │   │   ├── capture/              P1 — Exercises page, reference approval panel
│   │   │   ├── perception/           P3 — CameraStage (MediaPipe will mount here)
│   │   │   ├── sessions/             P1 — My Sessions
│   │   │   ├── replay/               P4 — MotionMirror, SkeletonViewport, timeline
│   │   │   ├── review/               P4 — Supervisor Workspace, review queue
│   │   │   ├── benchmark/            P2 — Research Lab, ChartContainer
│   │   │   └── settings/             P1 + P3 — Settings
│   │   ├── shared/
│   │   │   ├── components/           design-system components (Button, Card, Tabs, Dialog…)
│   │   │   ├── hooks/                useApiResource
│   │   │   ├── services/             apiClient (envelope + errors), exercises
│   │   │   ├── types/                contracts.ts (mirror of JSON Schema), api.ts
│   │   │   ├── utils/                cx
│   │   │   └── styles/               tokens.css, base.css, components.css
│   │   └── main.tsx
│   ├── tests/                        Vitest + Testing Library
│   └── package.json / package-lock.json / vite.config.ts / eslint.config.js
│
├── backend/                          FastAPI + SQLite
│   ├── app/
│   │   ├── main.py                   application factory (create_app)
│   │   ├── core/                     P1 — config, JSON logging, errors, request-id middleware, envelope
│   │   ├── api/                      P1 — router registration (/api/v1), deps, health
│   │   ├── contracts/                P1 + all — Pydantic contract models (DRAFT 1.0), schema export
│   │   ├── db/                       P1 — Database (connections, transactions), migration runner
│   │   ├── references/               P1 — GET /exercises; future reference APIs
│   │   ├── sessions/                 P1 — (not started) orchestration, persistence, access
│   │   ├── perception/               P3 — (not started) validation, quality, features, fuzzy
│   │   ├── replay/                   P4 — (not started) DTW, pause
│   │   ├── review/                   P4 — (not started) review events
│   │   └── benchmark/                P2 — (not started) benchmark artefact reader
│   ├── migrations/                   0001_initial.sql (infrastructure only)
│   ├── tests/                        pytest: health, database, API conventions, contracts, exercises
│   └── requirements.txt / requirements-dev.txt / pyproject.toml / .env.example
│
├── ml/                               P2 — offline benchmark (separate dependencies)
│   ├── datasets/ preprocessing/ features/ models/ training/ evaluation/
│   ├── configs/                      example experiment configuration (shape only)
│   ├── common/                       run-manifest + subject-fold validation (tested)
│   └── tests/
│
├── contracts/jsonschema/v1/          generated contract JSON Schema (do not edit)
├── fixtures/synthetic/               labelled synthetic inputs + SHA-256 manifest
├── tests/
│   ├── contracts/                    fixture integrity, schema coverage, _requirements isolation
│   ├── integration/                  live HTTP smoke test (opt-in)
│   └── acceptance/                   A1–A8 tracking (not started)
├── wearable/README.md                P3 — gated Apple Watch plan
├── docs/                             architecture, api, decisions, privacy, testing, contributions, experiments
├── scripts/                          setup / dev / test-all (.ps1 + .sh), schema export, fixture generator
├── .github/                          CI workflow, PR template, issue templates
├── _requirements/                    local-only requirements package (git-ignored)
├── .env.example · .gitignore · ruff.toml · README.md · CONTRIBUTING.md
```

## Dependency rules

- `frontend/src/app` may import any feature's `index.ts`; features import `shared/` and
  other features only through `index.ts`.
- Backend feature packages depend on `core`, `contracts` and `db`; P1's orchestrator
  (future, in `sessions/`) is the only place that composes perception + replay.
- `ml/` is never imported by `backend/` at runtime; the benchmark API reads exported
  artefacts only.
- Nothing imports `_requirements/`.
