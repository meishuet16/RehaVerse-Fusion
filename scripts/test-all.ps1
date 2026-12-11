# Run every local check that CI runs (Windows). Run from anywhere.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$py = "$root/backend/.venv/Scripts/python"
$ruff = "$root/backend/.venv/Scripts/ruff"

function Invoke-Step($name, [scriptblock]$block) {
  Write-Host "`n== $name" -ForegroundColor Cyan
  & $block
  if ($LASTEXITCODE -ne 0) { throw "$name failed" }
}

Push-Location $root
try {
  Invoke-Step 'Python lint' { & $ruff check backend scripts tests ml; & $ruff format --check backend scripts tests ml }
  Invoke-Step 'Backend tests' { Push-Location backend; & $py -m pytest; Pop-Location }
  Invoke-Step 'Contract schema' { & $py scripts/export_contract_schemas.py --check }
  Invoke-Step 'Synthetic fixtures' { & $py scripts/generate_synthetic_fixtures.py --check }
  Invoke-Step 'Cross-module tests' { & $py -m pytest tests }
  Invoke-Step 'ML tests' { Push-Location ml; & $py -m pytest; Pop-Location }
  Push-Location frontend
  Invoke-Step 'Frontend lint' { npm run lint }
  Invoke-Step 'Frontend format' { npm run format:check }
  Invoke-Step 'Frontend types' { npm run typecheck }
  Invoke-Step 'Frontend tests' { npm test }
  Invoke-Step 'Frontend build' { npm run build }
  Pop-Location
  Write-Host "`nAll checks passed." -ForegroundColor Green
} finally { Pop-Location }
