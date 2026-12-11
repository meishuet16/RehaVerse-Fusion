# Start the Vite dev server on http://localhost:5173 (Windows). API calls are proxied to :8000.
$root = Split-Path -Parent $PSScriptRoot
Set-Location "$root/frontend"
npm run dev
