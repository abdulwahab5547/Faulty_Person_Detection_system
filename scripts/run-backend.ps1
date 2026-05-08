# Run the FastAPI backend (camera workers + REST + WebSocket).
# Usage: .\scripts\run-backend.ps1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path ".\.venv\Scripts\Activate.ps1")) {
    Write-Host "Virtualenv missing. Run .\bootstrap.ps1 first." -ForegroundColor Red
    exit 1
}
. .\.venv\Scripts\Activate.ps1

Set-Location backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
