from __future__ import annotations

import threading

from loguru import logger
from sqlalchemy import select

from app.db.database import SessionLocal
from app.db.models import Camera
from app.pipeline.camera_worker import CameraConfig, CameraWorker

_workers: dict[int, CameraWorker] = {}
_lock = threading.Lock()
# Optional callable injected from main: takes detections, returns track_meta.
_on_detections_factory = None


def set_on_detections_factory(factory) -> None:
    global _on_detections_factory
    _on_detections_factory = factory


def start_all_active() -> None:
    with SessionLocal() as db:
        cams = db.execute(select(Camera).where(Camera.is_active.is_(True))).scalars().all()

    if not cams:
        logger.warning("No active cameras configured. Add rows to the `cameras` table.")
        return

    for c in cams:
        start_one(CameraConfig(id=c.id, name=c.name, source_url=c.source_url))


def start_one(cfg: CameraConfig) -> CameraWorker:
    with _lock:
        existing = _workers.get(cfg.id)
        if existing and existing.is_alive():
            return existing
        w = CameraWorker(cfg)
        if _on_detections_factory is not None:
            w.on_detections = _on_detections_factory(cfg.id)
        _workers[cfg.id] = w
        w.start()
        return w


def stop_all() -> None:
    with _lock:
        workers = list(_workers.values())
        _workers.clear()
    for w in workers:
        w.stop()
    for w in workers:
        w.join(timeout=5.0)


def list_active() -> list[int]:
    with _lock:
        return [cid for cid, w in _workers.items() if w.is_alive()]
