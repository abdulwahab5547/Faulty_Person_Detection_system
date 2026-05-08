from dataclasses import dataclass

import numpy as np
from loguru import logger
from ultralytics import YOLO

from app.config import settings


@dataclass
class Detection:
    track_id: int | None
    bbox: tuple[int, int, int, int]   # x1, y1, x2, y2
    confidence: float

    @property
    def width(self) -> int:
        return self.bbox[2] - self.bbox[0]

    @property
    def height(self) -> int:
        return self.bbox[3] - self.bbox[1]


class PersonDetector:
    """YOLOv8 person detector with built-in BoT-SORT tracker.

    Loaded once per process. The `track()` call is stateful per camera, so
    each CameraWorker should hold its own PersonDetector instance OR use
    `persist=True` with a stable identifier — we go with one instance per camera.
    """

    PERSON_CLASS_ID = 0  # COCO

    def __init__(self) -> None:
        logger.info(f"Loading YOLO model: {settings.yolo_model} on {settings.device}")
        self.model = YOLO(settings.yolo_model)
        self.model.to(settings.device)

    def track(self, frame: np.ndarray) -> list[Detection]:
        results = self.model.track(
            frame,
            persist=True,
            classes=[self.PERSON_CLASS_ID],
            conf=settings.yolo_conf_threshold,
            tracker=settings.yolo_tracker,
            verbose=False,
            device=settings.device,
        )
        if not results:
            return []
        r = results[0]
        if r.boxes is None or len(r.boxes) == 0:
            return []

        xyxy = r.boxes.xyxy.cpu().numpy().astype(int)
        conf = r.boxes.conf.cpu().numpy()
        track_ids = (
            r.boxes.id.int().cpu().numpy().tolist()
            if r.boxes.id is not None
            else [None] * len(xyxy)
        )

        detections: list[Detection] = []
        for box, c, tid in zip(xyxy, conf, track_ids, strict=True):
            detections.append(
                Detection(
                    track_id=int(tid) if tid is not None else None,
                    bbox=(int(box[0]), int(box[1]), int(box[2]), int(box[3])),
                    confidence=float(c),
                )
            )
        return detections
