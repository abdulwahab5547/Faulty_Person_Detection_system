# Prerequisites — install these once before running `bootstrap.ps1`

These five things must be installed manually on the target Windows machine. They cannot be auto-installed safely. After installing, **reboot once** (PATH changes need a fresh shell), open PowerShell, and run the verification command beside each item.

## 1. Python 3.10 or 3.11

- Download: https://www.python.org/downloads/windows/ (pick the latest 3.11.x installer).
- During install, **tick "Add python.exe to PATH"** at the bottom of the first screen.
- Verify:
  ```powershell
  python --version
  # → Python 3.11.x
  ```
- Do **not** use 3.13 — some ML wheels (insightface, torchreid) lag behind.

## 2. Node.js 18+ LTS

- Download: https://nodejs.org/en/download/ (LTS, Windows Installer, 64-bit).
- Default options are fine.
- Verify:
  ```powershell
  node --version    # → v20.x.x or v18.x.x
  npm --version     # → 10.x.x or 9.x.x
  ```

## 3. Docker Desktop for Windows

- Download: https://www.docker.com/products/docker-desktop/
- Install. On first launch it may ask to enable WSL2 — accept; it will install the WSL2 backend automatically.
- **Start Docker Desktop** from the Start menu and wait until the whale icon in the system tray stops animating.
- Verify:
  ```powershell
  docker ps
  # → CONTAINER ID  IMAGE  ...   (an empty table is fine)
  docker info
  # → must NOT say "Cannot connect to the Docker daemon"
  ```

## 4. NVIDIA GPU driver (RTX 3050 or similar)

You only need the **driver** — not the full CUDA Toolkit. Modern drivers ship the CUDA 12.x runtime that PyTorch and onnxruntime-gpu need.

- Download the latest Game Ready or Studio driver: https://www.nvidia.com/Download/index.aspx
  - Product Type: GeForce
  - Series: GeForce RTX 30 Series (Notebooks)
  - Product: GeForce RTX 3050 Laptop GPU
  - OS: Windows 11 (or 10) 64-bit
- Install with default settings; reboot.
- Verify:
  ```powershell
  nvidia-smi
  ```
  You should see your GPU listed and `CUDA Version: 12.x` in the top-right of the table. If the version is lower, update the driver.

## 5. Git

- Download: https://git-scm.com/download/win
- Default options are fine.
- Verify:
  ```powershell
  git --version
  # → git version 2.x.x
  ```

---

## Then run

```powershell
git clone <repo-url> Faulty_Person_Detection_system
cd Faulty_Person_Detection_system
.\bootstrap.ps1
```

If PowerShell refuses to run the script with an "execution policy" error, run this once and try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

---

## Optional: DroidCam (for the second camera)

You only need this when you're ready to test cross-camera Re-ID. The webcam alone is enough to validate the system first.

- Install **DroidCam** on your phone (Play Store / App Store).
- Install the **DroidCam Client** on your laptop (https://www.dev47apps.com/) — actually not strictly required since we use the HTTP MJPEG URL directly.
- Open DroidCam on the phone, connect to the same Wi-Fi as the laptop.
- Note the IP shown on the phone, e.g. `192.168.1.42` and the port (usually `4747`).
- Test in browser: `http://192.168.1.42:4747/video` should show a live feed.
- Update the seeded camera 2 to point at it:
  ```powershell
  python backend\scripts\seed_cameras.py --cam2 http://192.168.1.42:4747/video
  ```
- Restart `run-backend.ps1`; the second tile in the dashboard will start streaming.
