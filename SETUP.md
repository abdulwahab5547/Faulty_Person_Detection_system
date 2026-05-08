# Setup walkthrough (Windows + NVIDIA GPU)

## 0. Requirements

- Windows 10/11
- NVIDIA GPU with CUDA 12.1 driver (run `nvidia-smi` to confirm)
- Docker Desktop running
- Python 3.10 or 3.11
- Node 18+ and npm
- (Optional) DroidCam app installed on your phone — note its `http://<phone-ip>:4747/video` URL

## 1. Database

```powershell
docker compose -f docker/docker-compose.yml up -d
docker ps                          # confirm fpds-postgres healthy
```

The container auto-installs the `vector` and `pgcrypto` extensions on first boot.

## 2. Backend

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# CUDA-enabled torch first (must match your CUDA toolkit; cu121 is recommended)
pip install torch==2.4.1+cu121 torchvision==0.19.1+cu121 --index-url https://download.pytorch.org/whl/cu121

pip install -r backend/requirements.txt
copy backend\.env.example backend\.env

cd backend
alembic upgrade head
python scripts/download_models.py    # one-time: ~500MB of weights (YOLOv8x + InsightFace + OSNet)
python scripts/seed_cameras.py        # adds Webcam (idx 0) + Phone-1 (DroidCam URL)
# Tip: pass --cam2 with your real DroidCam URL, e.g.
#   python scripts/seed_cameras.py --cam2 http://192.168.1.42:4747/video
```

## 3. Run

Two terminals.

**Terminal A — backend:**
```powershell
.\.venv\Scripts\Activate.ps1
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

You should see logs like:
```
Loading YOLO model: yolov8x.pt on cuda
[cam 1] opening source: 0
Loading InsightFace (buffalo_l) with providers ['CUDAExecutionProvider', 'CPUExecutionProvider']
```

**Terminal B — frontend:**
```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## 4. Verify

1. **Live page** shows two camera tiles streaming.
2. Stand in front of the webcam — green box appears with an ID like `ID a3f2c1d4`.
3. Walk away >5s, walk back — same ID re-appears, **Persons** page sighting count increases.
4. Move to the second camera (DroidCam) — same ID continues across cameras.
5. Click into a person on the **Persons** page → **Mark as Faulty**.
6. Walk in front of either camera — overlay turns red, a red toast pops up, **Alerts** page lists a new alert.
7. Restart `uvicorn` — persons + faulty flag persist.

## 5. Tuning (Phase 7)

If you get *false matches* (different people merged):
- Raise `FACE_MATCH_THRESHOLD` (e.g. 0.6).
- Raise `BODY_MATCH_THRESHOLD` (e.g. 0.8).
- Lower `BODY_MATCH_RECENT_MINUTES` (e.g. 5).

If you get *missed matches* (same person → multiple IDs):
- Lower `FACE_MATCH_THRESHOLD` (e.g. 0.5).
- Lower `BODY_MATCH_THRESHOLD` (e.g. 0.7).

If FPS is too low:
- Lower `EMBED_EVERY_N_FRAMES` (more skipping = faster).
- Switch `YOLO_MODEL=yolov8m.pt` for ~2× speed at small accuracy cost.

## 6. Troubleshooting

| Symptom | Fix |
|---|---|
| `cv2.VideoCapture` opens 0 but no frames | Close any app holding the webcam (Zoom, Teams). |
| DroidCam URL hangs | Ensure phone + PC on same Wi-Fi; open URL in browser to test. |
| `CUDAExecutionProvider not available` | `pip install onnxruntime-gpu` (already in requirements). Confirm CUDA 12.x. |
| pgvector "type vector does not exist" | Re-run `docker compose up -d` so the init SQL runs. Or `psql -c 'CREATE EXTENSION vector;'`. |
| `torchreid` import error | `pip install torchreid` ; if older API, code handles both module paths. |

## 7. Stopping

```powershell
docker compose -f docker/docker-compose.yml down
```
The Postgres volume `fpds_pg_data` persists between runs. Add `-v` to wipe.
