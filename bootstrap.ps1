# Faulty Person Detection — one-shot Windows installer.
# Idempotent: safe to re-run after fixing a problem.
# Usage:   .\bootstrap.ps1
#
# Prereqs (install manually first; see PREREQUISITES.md):
#   - Python 3.10 or 3.11 on PATH
#   - Node.js 18+ on PATH
#   - Docker Desktop running
#   - NVIDIA driver with CUDA 12.x runtime (RTX 3050 or similar)
#   - Git

$ErrorActionPreference = "Stop"

# Anchor to the directory this script lives in, regardless of caller's CWD.
$Root = $PSScriptRoot
Set-Location $Root

function Section($title) {
    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host " $title" -ForegroundColor Cyan
    Write-Host "============================================================" -ForegroundColor Cyan
}

function Fail($msg, $hint = "") {
    Write-Host ""
    Write-Host "ERROR: $msg" -ForegroundColor Red
    if ($hint) { Write-Host "Fix:   $hint" -ForegroundColor Yellow }
    exit 1
}

function Need-Cmd($name, $hint) {
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if (-not $cmd) { Fail "$name is not on PATH." $hint }
    return $cmd.Source
}

# ---------------------------------------------------------------- 1. Pre-flight
Section "1/13  Pre-flight checks"

Need-Cmd python "Install Python 3.11 from https://www.python.org/downloads/ and tick 'Add Python to PATH'." | Out-Null
$pyVersion = (& python --version) 2>&1
Write-Host "  python : $pyVersion"

Need-Cmd node "Install Node.js 18+ LTS from https://nodejs.org/" | Out-Null
Write-Host "  node   : $((& node --version))"
Need-Cmd npm  "Install Node.js 18+ LTS from https://nodejs.org/" | Out-Null
Write-Host "  npm    : $((& npm --version))"

Need-Cmd docker "Install Docker Desktop for Windows from https://www.docker.com/products/docker-desktop/" | Out-Null
& docker info *> $null
if ($LASTEXITCODE -ne 0) {
    Fail "Docker is installed but not running." "Open Docker Desktop from the Start menu, wait until the whale icon is steady, and re-run this script."
}
Write-Host "  docker : $(((& docker --version) -split ',')[0])"

Need-Cmd git "Install Git from https://git-scm.com/" | Out-Null
Write-Host "  git    : $((& git --version))"

$nvidiaCmd = Get-Command nvidia-smi -ErrorAction SilentlyContinue
if ($nvidiaCmd) {
    $smi = (& nvidia-smi --query-gpu=name,driver_version --format=csv,noheader) 2>&1
    Write-Host "  GPU    : $smi"
} else {
    Write-Host "  GPU    : nvidia-smi not found." -ForegroundColor Yellow
    Write-Host "           Will install CUDA torch wheels anyway, but inference will fall back to CPU at runtime." -ForegroundColor Yellow
    Write-Host "           For RTX 3050, install the latest NVIDIA driver from https://www.nvidia.com/Download/" -ForegroundColor Yellow
}

# ---------------------------------------------------------------- 2. venv
Section "2/13  Python virtualenv"

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Host "  Creating .venv ..."
    & python -m venv .venv
    if ($LASTEXITCODE -ne 0) { Fail "venv creation failed." "Try `python -m pip install --upgrade pip` and re-run." }
} else {
    Write-Host "  .venv already exists -- reusing."
}
. .\.venv\Scripts\Activate.ps1
Write-Host "  Activated $(& python -c 'import sys; print(sys.executable)')"

# ---------------------------------------------------------------- 3. pip
Section "3/13  Upgrade pip + wheel"
& python -m pip install --upgrade pip wheel
if ($LASTEXITCODE -ne 0) { Fail "pip upgrade failed." "Check your internet connection or proxy settings." }

# ---------------------------------------------------------------- 4. CUDA torch
Section "4/13  Install CUDA-enabled torch (cu121)"

$torchInstalled = $false
try {
    $check = & python -c "import torch; print(torch.__version__, torch.cuda.is_available())" 2>$null
    if ($LASTEXITCODE -eq 0 -and $check) {
        Write-Host "  torch already installed: $check"
        $torchInstalled = $true
    }
} catch {}

if (-not $torchInstalled) {
    Write-Host "  Installing torch==2.4.1+cu121 (~2.5 GB download, takes a few minutes)..."
    & pip install torch==2.4.1+cu121 torchvision==0.19.1+cu121 `
        --index-url https://download.pytorch.org/whl/cu121
    if ($LASTEXITCODE -ne 0) {
        Fail "torch install failed." "Verify internet access to download.pytorch.org. If behind a corporate proxy set HTTP_PROXY/HTTPS_PROXY."
    }
}

# ---------------------------------------------------------------- 5. backend deps
Section "5/13  Install backend Python deps"
& pip install -r backend\requirements.txt
if ($LASTEXITCODE -ne 0) {
    Fail "pip install -r backend\requirements.txt failed." "Scroll up for the failing package; common cause is a transient network error -- re-run the script."
}

# ---------------------------------------------------------------- 6. .env
Section "6/13  Bootstrap backend\.env"
if (-not (Test-Path "backend\.env")) {
    Copy-Item "backend\.env.example" "backend\.env"
    Write-Host "  Created backend\.env from .env.example"
} else {
    Write-Host "  backend\.env already exists -- leaving it untouched."
}

# ---------------------------------------------------------------- 7. Postgres
Section "7/13  Start PostgreSQL + pgvector container"
& docker compose -f docker\docker-compose.yml up -d
if ($LASTEXITCODE -ne 0) {
    Fail "docker compose up failed." "Confirm Docker Desktop is running (whale icon in system tray)."
}

# ---------------------------------------------------------------- 8. wait healthy
Section "8/13  Wait for Postgres to become healthy"
$maxTries = 30
$ready = $false
for ($i = 1; $i -le $maxTries; $i++) {
    & docker exec fpds-postgres pg_isready -U fpds -d fpds *> $null
    if ($LASTEXITCODE -eq 0) {
        $ready = $true
        Write-Host "  Postgres ready after $i probe(s)."
        break
    }
    Start-Sleep -Seconds 2
    Write-Host "  ...waiting ($i/$maxTries)"
}
if (-not $ready) {
    Fail "Postgres did not become healthy within 60s." "Run `docker logs fpds-postgres` to inspect; then re-run bootstrap.ps1."
}

# ---------------------------------------------------------------- 9. Alembic
Section "9/13  Apply database migrations"
Push-Location backend
& alembic upgrade head
$rc = $LASTEXITCODE
Pop-Location
if ($rc -ne 0) {
    Fail "alembic upgrade head failed." "Confirm DATABASE_URL in backend\.env matches the docker-compose credentials (fpds/fpds_dev_password@localhost:5432/fpds)."
}

# ---------------------------------------------------------------- 10. Models
Section "10/13  Download model weights (one-time, ~500 MB)"
Push-Location backend
& python scripts\download_models.py
$rc = $LASTEXITCODE
Pop-Location
if ($rc -ne 0) {
    Fail "Model download failed." "Re-run the script -- downloads resume from cache. Or pre-pull manually: see backend\scripts\download_models.py."
}

# ---------------------------------------------------------------- 11. Seed
Section "11/13  Seed cameras (idempotent)"
Push-Location backend
& python scripts\seed_cameras.py
$rc = $LASTEXITCODE
Pop-Location
if ($rc -ne 0) {
    Fail "Camera seeding failed." "Inspect output above. The script is idempotent and safe to re-run."
}
Write-Host "  Default cam2 placeholder URL is http://192.168.1.42:4747/video."
Write-Host "  Update later with: python backend\scripts\seed_cameras.py --cam2 http://<phone-ip>:4747/video"

# ---------------------------------------------------------------- 12. Frontend
Section "12/13  Install frontend npm deps"
Push-Location frontend
& npm install
$rc = $LASTEXITCODE
Pop-Location
if ($rc -ne 0) { Fail "npm install failed." "Re-run; npm sometimes flakes on first run. If persistent, delete frontend\node_modules and try again." }

# ---------------------------------------------------------------- 13. Done
Section "13/13  All set"
Write-Host ""
Write-Host "Next steps -- open two PowerShell windows:" -ForegroundColor Green
Write-Host "  Terminal A  :  .\scripts\run-backend.ps1"
Write-Host "  Terminal B  :  .\scripts\run-frontend.ps1"
Write-Host ""
Write-Host "Then open    :  http://localhost:5173" -ForegroundColor Green
Write-Host ""
