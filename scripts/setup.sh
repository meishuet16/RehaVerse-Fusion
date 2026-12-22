#!/usr/bin/env bash
# One-time local setup on macOS / Linux. Run from the repository root: ./scripts/setup.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "== Backend: virtual environment and dependencies"
cd "$ROOT/backend"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements-dev.txt
# Lightweight ML test dependencies (the same file CI uses), needed by scripts/test-all.sh
.venv/bin/python -m pip install -r ../ml/requirements-ci.txt
echo "== Backend: database migrations"
.venv/bin/python -m app.db.migrate

echo "== Frontend: dependencies (from lockfile)"
cd "$ROOT/frontend"
npm ci

echo "Setup complete. Start the app with ./scripts/dev-backend.sh and ./scripts/dev-frontend.sh"
