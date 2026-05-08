from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from loguru import logger

from app.api import alerts as alerts_api
from app.api import cameras as cameras_api
from app.api import persons as persons_api
from app.api import ws as ws_api
from app.config import settings
from app.pipeline import registry
from app.pipeline.event_bus import event_bus


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.ensure_dirs()
    event_bus.attach_loop(asyncio.get_running_loop())

    # Phase 3 hook: install matching factory if available.
    try:
        from app.matching.matcher import build_on_detections_for_camera

        registry.set_on_detections_factory(build_on_detections_for_camera)
        logger.info("Matching service installed; embeddings will run on detections.")
    except Exception as e:
        logger.warning(f"Matching service not available — running detection only ({e})")

    registry.start_all_active()
    try:
        yield
    finally:
        logger.info("shutting down camera workers...")
        registry.stop_all()


app = FastAPI(title="Faulty Person Detection System", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(cameras_api.router)
app.include_router(cameras_api.stream_router)
app.include_router(persons_api.router)
app.include_router(alerts_api.router)
app.include_router(ws_api.router)

settings.ensure_dirs()
app.mount("/storage", StaticFiles(directory=str(settings.storage_dir)), name="storage")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "active_cameras": registry.list_active()}
