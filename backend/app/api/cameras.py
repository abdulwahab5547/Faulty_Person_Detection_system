from __future__ import annotations

import time

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Camera
from app.db.schemas import CameraIn, CameraOut
from app.pipeline import registry
from app.pipeline.camera_worker import CameraConfig
from app.pipeline.frame_broker import frame_broker

router = APIRouter(prefix="/api/cameras", tags=["cameras"])


@router.get("", response_model=list[CameraOut])
def list_cameras(db: Session = Depends(get_db)) -> list[Camera]:
    return list(db.execute(select(Camera).order_by(Camera.id)).scalars())


@router.post("", response_model=CameraOut, status_code=201)
def create_camera(payload: CameraIn, db: Session = Depends(get_db)) -> Camera:
    cam = Camera(**payload.model_dump())
    db.add(cam)
    db.commit()
    db.refresh(cam)
    if cam.is_active:
        registry.start_one(
            CameraConfig(id=cam.id, name=cam.name, source_url=cam.source_url)
        )
    return cam


@router.get("/active", response_model=list[int])
def active_cameras() -> list[int]:
    return registry.list_active()


stream_router = APIRouter(prefix="/api/stream", tags=["stream"])


def _mjpeg_generator(camera_id: int, fps_cap: float = 25.0):
    boundary = b"--frame"
    last_version = 0
    min_interval = 1.0 / fps_cap if fps_cap > 0 else 0.0
    last_emit = 0.0
    while True:
        jpeg, version = frame_broker.wait_for_new(camera_id, last_version, timeout=10.0)
        if jpeg is None:
            time.sleep(0.1)
            continue
        last_version = version

        if min_interval > 0:
            now = time.time()
            wait = min_interval - (now - last_emit)
            if wait > 0:
                time.sleep(wait)
            last_emit = time.time()

        yield (
            boundary
            + b"\r\nContent-Type: image/jpeg\r\nContent-Length: "
            + str(len(jpeg)).encode("ascii")
            + b"\r\n\r\n"
            + jpeg
            + b"\r\n"
        )


@stream_router.get("/{camera_id}")
def stream_camera(camera_id: int, db: Session = Depends(get_db)) -> StreamingResponse:
    cam = db.get(Camera, camera_id)
    if cam is None:
        raise HTTPException(404, "camera not found")
    return StreamingResponse(
        _mjpeg_generator(camera_id),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )
