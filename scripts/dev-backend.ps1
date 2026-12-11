# Start the FastAPI backend on http://localhost:8000 (Windows).
$root = Split-Path -Parent $PSScriptRoot
Set-Location "$root/backend"
./.venv/Scripts/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
