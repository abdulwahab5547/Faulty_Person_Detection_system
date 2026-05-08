# Faulty Person Detection System

AI-based surveillance system that captures persons from one or more cameras, assigns each a unique ID, logs every appearance, and automatically flags persons you've marked as "faulty/suspicious" the moment they reappear on any camera.

![dashboard](https://placehold.co/900x320?text=Live+%E2%80%A2+Persons+%E2%80%A2+Alerts&font=raleway)

## Stack

- **Backend**: Python 3.10+, FastAPI, SQLAlchemy 2.0, Alembic
- **Database**: PostgreSQL 16 + pgvector (cosine similarity search on embeddings)
- **Models** (all GPU, all SOTA-tier):
  - Person detection: **YOLOv8x** (Ultralytics)
  - Tracking: **BoT-SORT** (built into Ultralytics)
  - Face detection + recognition: **InsightFace `buffalo_l`** (RetinaFace + ArcFace R100, 512-d)
  - Person Re-ID: **OSNet-AIN x1.0** (TorchReID, 512-d)
- **Frontend**: React 18 + Vite + TypeScript + TailwindCSS + TanStack Query
- **Live video**: MJPEG over HTTP (one endpoint per camera)
- **Real-time events**: WebSocket

---

## Run on a fresh Windows machine — three steps

### Step 1 — install the 5 manual prerequisites

Python 3.11, Node 18+, Docker Desktop, NVIDIA driver, Git.

Full instructions with download links and verification commands are in **[PREREQUISITES.md](PREREQUISITES.md)**.

### Step 2 — clone and bootstrap

```powershell
git clone <repo-url> Faulty_Person_Detection_system
cd Faulty_Person_Detection_system
.\bootstrap.ps1
```

`bootstrap.ps1` is idempotent — safe to re-run if anything fails. It will:

1. Verify all prerequisites are on PATH and Docker is running.
2. Create a Python virtualenv in `.venv\`.
3. Install CUDA-enabled torch (cu121) + the rest of `backend\requirements.txt`.
4. Copy `backend\.env.example` → `backend\.env`.
5. Start the PostgreSQL+pgvector Docker container and wait for it to become healthy.
6. Apply Alembic migrations.
7. Download model weights (~500 MB; YOLOv8x + InsightFace + OSNet).
8. Seed two default cameras (webcam at index 0, DroidCam placeholder).
9. Install frontend `node_modules`.

Total time on a clean box: ~5–15 minutes (mostly the model and torch downloads).

### Step 3 — run

Open two PowerShell windows in the project root:

```powershell
# Terminal A — backend (camera workers + REST + WebSocket)
.\scripts\run-backend.ps1
```

```powershell
# Terminal B — frontend (Vite dev server)
.\scripts\run-frontend.ps1
```

Open **http://localhost:5173** in your browser.

---

## End-to-end test

1. The **Live** page shows two camera tiles. Tile 1 (webcam) should immediately stream.
2. Stand in front of the webcam — green box appears with an `ID xxxxxxxx` overlay.
3. Switch to the **Persons** page — a new card with your face thumbnail.
4. Walk away ≥ 5 seconds, then come back — the same ID is reused (sighting count increments).
5. Click into the person → enter a reason → **Mark as Faulty**.
6. Walk in front of the camera again — the overlay turns red, a red toast appears, and a row is added on the **Alerts** page.
7. Restart `run-backend.ps1` — your data persists (it lives in Postgres).

To enable the second camera (DroidCam), see **[PREREQUISITES.md → Optional: DroidCam](PREREQUISITES.md#optional-droidcam-for-the-second-camera)**.

---

## How it works

For each frame from each camera:

1. **YOLOv8x** detects persons.
2. **BoT-SORT** assigns a stable track ID across frames.
3. Every Nth frame (configurable), **InsightFace** computes a 512-d face embedding and **OSNet** computes a 512-d body embedding for each track.
4. The **MatchingService** searches `pgvector` HNSW indexes:
   - Face cosine sim ≥ 0.55 → match.
   - Else body cosine sim ≥ 0.75 (and last seen within 10 min) → match.
   - Else → create a new `persons` row with a unique `public_uid`.
5. The matched/new person gets a **sighting** row (camera + entry timestamp).
6. If `is_faulty = true`, a WebSocket alert is broadcast and the live overlay turns red.

---

## Tuning

All thresholds and the YOLO model live in `backend\.env`. The most useful knobs:

| Variable | Default | Meaning |
|---|---|---|
| `YOLO_MODEL` | `yolov8x.pt` | Switch to `yolov8m.pt` for ~2× speed and half the VRAM (still very accurate). |
| `FACE_MATCH_THRESHOLD` | `0.55` | Higher → fewer false merges, more "new person" rows. |
| `BODY_MATCH_THRESHOLD` | `0.75` | Same idea for body Re-ID. |
| `BODY_MATCH_RECENT_MINUTES` | `10` | How recently a body embedding is allowed to match (clothes change). |
| `EMBED_EVERY_N_FRAMES` | `15` | Lower → more frequent re-embedding, higher CPU/GPU load. |

After editing `.env`, restart `run-backend.ps1`.

---

## Project layout

```
backend\          FastAPI app + camera pipeline + matching service
  app\
    api\          REST + WebSocket endpoints
    db\           SQLAlchemy models + schemas
    detection\    YOLO + tracker
    embedding\    InsightFace + TorchReID
    matching\     pgvector cosine search + match-or-create
    pipeline\     Per-camera worker thread, frame broker, event bus
  alembic\        DB migrations
  scripts\        download_models.py, seed_cameras.py
  storage\        Face/body/sighting JPEG thumbnails (gitignored)
  requirements.txt

frontend\         React + Vite + TS + Tailwind dashboard
  src\
    pages\        LivePage, PersonsPage, PersonDetailPage, AlertsPage
    components\   CameraTile, PersonCard, FaultyBadge, AlertToast
    api\          axios client + WebSocket hook
    store\        Zustand (toasts)

docker\           docker-compose.yml (postgres + pgvector)
scripts\          run-backend.ps1, run-frontend.ps1
bootstrap.ps1     One-shot installer (entry point)
PREREQUISITES.md  Manual prereqs and verification
SETUP.md          Long-form setup walkthrough + troubleshooting
```

---

## Troubleshooting

See **[SETUP.md → Troubleshooting](SETUP.md#6-troubleshooting)** for the table of common issues. Most of the time, re-running `.\bootstrap.ps1` after a fix is the right move — the script is idempotent.
