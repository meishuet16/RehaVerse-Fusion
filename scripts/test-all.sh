#!/usr/bin/env bash
# Run every local check that CI runs (macOS / Linux).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/backend/.venv/bin/python"
RUFF="$ROOT/backend/.venv/bin/ruff"
cd "$ROOT"
step() { printf '\n== %s\n' "$1"; }

step "Python lint";        "$RUFF" check backend scripts tests ml && "$RUFF" format --check backend scripts tests ml
step "Backend tests";      (cd backend && "$PY" -m pytest)
step "Contract schema";    "$PY" scripts/export_contract_schemas.py --check
step "Synthetic fixtures"; "$PY" scripts/generate_synthetic_fixtures.py --check
step "Cross-module tests"; "$PY" -m pytest tests
step "ML tests";           (cd ml && "$PY" -m pytest)
cd frontend
step "Frontend lint";      npm run lint
step "Frontend format";    npm run format:check
step "Frontend types";     npm run typecheck
step "Frontend tests";     npm test
step "Frontend build";     npm run build
printf '\nAll checks passed.\n'
