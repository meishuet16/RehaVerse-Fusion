# One-time local setup on Windows (PowerShell). Run from the repository root:
#   ./scripts/setup.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

Write-Host '== Backend: virtual environment and dependencies'
Push-Location "$root/backend"
if (-not (Test-Path .venv)) { py -3 -m venv .venv }
./.venv/Scripts/python -m pip install --upgrade pip
./.venv/Scripts/python -m pip install -r requirements-dev.txt
# Lightweight ML test dependencies (the same file CI uses), needed by scripts/test-all.ps1
./.venv/Scripts/python -m pip install -r ../ml/requirements-ci.txt
Write-Host '== Backend: database migrations'
./.venv/Scripts/python -m app.db.migrate
Pop-Location

Write-Host '== Frontend: dependencies (from lockfile)'
Push-Location "$root/frontend"
npm ci
Pop-Location

Write-Host 'Setup complete. Start the app with ./scripts/dev-backend.ps1 and ./scripts/dev-frontend.ps1'
