from __future__ import annotations

import threading
import time
from dataclasses import dataclass

import cv2
from loguru import logger

from app.config import settings
from app.detection.yolo_detector import Detection, PersonDetector
from app.pipeline.event_bus import event_bus
from app.pipeline.frame_broker import frame_broker
from app.utils.images import draw_overlay, encode_jpeg


@dataclass
class CameraConfig:
    id: int
    name: str
    source_url: str  # "0" → webcam index 0; URL → http/rtsp


def _resolve_source(source_url: str) -> int | str:
    s = source_url.strip()
    if s.isdigit():
        return int(s)
    return s


class CameraWorker(threading.Thread):
    """Reads one camera, runs detection+tracking, publishes annotated frames.

    Phase 2: detection + tracking + overlay. The matching/embedding pipeline
    plugs in via `on_detections` (set by Phase 3).
    """

    def __init__(self, cfg: CameraConfig) -> None:
        super().__init__(name=f"CameraWorker-{cfg.id}", daemon=True)
        self.cfg = cfg
        self._stop = threading.Event()
        self._detector: PersonDetector | None = None
        # Optional callable: (worker, frame, detections) -> dict[track_id, dict]
        # The dict per track contains keys like {'public_uid', 'is_faulty'} for overlay.
        self.on_detections: callable | None = None

    def stop(self) -> None:
        self._stop.set()

    def run(self) -> None:
        source = _resolve_source(self.cfg.source_url)
        logger.info(f"[cam {self.cfg.id}] opening source: {source!r}")

        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            logger.error(f"[cam {self.cfg.id}] failed to open source {source!r}")
            event_bus.publish(
                {"type": "camera_error", "camera_id": self.cfg.id, "message": "open_failed"}
            )
            return

        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        try:
            self._detector = PersonDetector()
        except Exception as e:
            logger.exception(f"[cam {self.cfg.id}] detector init failed: {e}")
            cap.release()
            return

        event_bus.publish({"type": "camera_started", "camera_id": self.cfg.id})

        last_log = time.time()
        frames = 0

        while not self._stop.is_set():
            ok, frame = cap.read()
            if not ok or frame is None:
                logger.warning(f"[cam {self.cfg.id}] read failed, retrying in 0.5s")
                time.sleep(0.5)
                # Try to reopen
                cap.release()
                cap = cv2.VideoCapture(source)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                continue

            try:
                detections = self._detector.track(frame)
            except Exception as e:
                logger.exception(f"[cam {self.cfg.id}] track error: {e}")
                detections = []

            track_meta: dict[int, dict] = {}
            if self.on_detections is not None and detections:
                try:
                    track_meta = self.on_detections(self, frame, detections) or {}
                except Exception as e:
                    logger.exception(f"[cam {self.cfg.id}] on_detections error: {e}")

            for d in detections:
                self._draw(frame, d, track_meta.get(d.track_id or -1))

            jpeg = encode_jpeg(frame, quality=80)
            if jpeg:
                frame_broker.publish(self.cfg.id, jpeg)

            frames += 1
            now = time.time()
            if now - last_log >= 5.0:
                fps = frames / (now - last_log)
                logger.debug(f"[cam {self.cfg.id}] {fps:.1f} fps, {len(detections)} dets")
                frames = 0
                last_log = now

        cap.release()
        event_bus.publish({"type": "camera_stopped", "camera_id": self.cfg.id})
        logger.info(f"[cam {self.cfg.id}] stopped")

    @staticmethod
    def _draw(frame, det: Detection, meta: dict | None) -> None:
        if meta is None:
            label = f"track {det.track_id}" if det.track_id is not None else "person"
            draw_overlay(frame, det.bbox, label, is_faulty=False)
            return
        uid = meta.get("public_uid")
        is_faulty = bool(meta.get("is_faulty"))
        short = uid.hex[:8] if uid else f"t{det.track_id}"
        prefix = "FAULTY " if is_faulty else "ID "
        draw_overlay(frame, det.bbox, f"{prefix}{short}", is_faulty=is_faulty)
