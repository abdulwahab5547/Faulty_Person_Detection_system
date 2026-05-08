# Run the React dev server.
# Usage: .\scripts\run-frontend.ps1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location (Join-Path $Root "frontend")

if (-not (Test-Path ".\node_modules")) {
    Write-Host "node_modules missing. Run .\bootstrap.ps1 first." -ForegroundColor Red
    exit 1
}
npm run dev
