#!/usr/bin/env bash
# Start the FastAPI backend on http://localhost:8000 (macOS / Linux).
set -euo pipefail
cd "$(dirname "$0")/../backend"
exec .venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
