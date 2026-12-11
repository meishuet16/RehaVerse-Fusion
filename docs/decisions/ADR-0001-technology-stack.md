# ADR-0001 — Technology stack for the Phase 0 foundation

- **Status:** Proposed (pending team approval)
- **Date:** 12 December 2026
- **Deciders:** P1 (coordinator) with P2, P3, P4

## Context

The proposal specifies a local React UI, FastAPI, NumPy/SciPy, scikit-learn, PyTorch,
SQLite, MediaPipe Tasks Vision in the web client, and Three.js only as appropriate.
Four students must develop in parallel with minimal integration conflicts.

## Decision

| Concern | Choice |
|---|---|
| Frontend | React 19 + TypeScript + Vite, React Router, feature-folder modules with lazy routes |
| Styling | Plain CSS with design tokens (custom properties) and a shared component library — no CSS framework |
| Testing | Vitest + Testing Library (frontend); pytest (backend, ml, cross-module) |
| Lint/format | ESLint (typescript-eslint, react-hooks) + Prettier; Ruff for Python |
| TypeScript version | 6.0.x — TypeScript 7 is not yet supported by typescript-eslint |
| Backend | FastAPI app factory, pydantic-settings config, pure-ASGI request-id middleware, JSON logs |
| Persistence | SQLite via stdlib `sqlite3`; forward-only numbered SQL migrations |
| Contracts | Pydantic models → JSON Schema (generated) → TypeScript types (checked) |
| ML | Separate `ml/` environment; CPU PyTorch; never a runtime dependency of the app |
| CI | GitHub Actions: frontend, backend, ml jobs; no GPU, datasets, weights or hardware |

## Consequences

- No ORM: schema and queries are explicit SQL; P1 reviews every migration.
- Heavy ML packages never slow down backend installs or CI.
- Docker, Redis, PostgreSQL and cloud services are deliberately not used.
