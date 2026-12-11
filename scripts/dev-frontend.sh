#!/usr/bin/env bash
# Start the Vite dev server on http://localhost:5173 (macOS / Linux). API calls are proxied to :8000.
set -euo pipefail
cd "$(dirname "$0")/../frontend"
exec npm run dev
