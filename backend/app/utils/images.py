from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np


def crop_bbox(frame: np.ndarray, bbox: tuple[int, int, int, int], pad: int = 0) -> np.ndarray:
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = bbox
    x1 = max(0, x1 - pad)
    y1 = max(0, y1 - pad)
    x2 = min(w, x2 + pad)
    y2 = min(h, y2 + pad)
    if x2 <= x1 or y2 <= y1:
        return np.zeros((1, 1, 3), dtype=np.uint8)
    return frame[y1:y2, x1:x2].copy()


def save_thumbnail(image: np.ndarray, target_dir: Path, prefix: str = "") -> str:
    target_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(tz=timezone.utc).strftime("%Y%m%d_%H%M%S")
    name = f"{prefix}{ts}_{uuid.uuid4().hex[:8]}.jpg"
    path = target_dir / name
    cv2.imwrite(str(path), image, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return str(path)


def encode_jpeg(frame: np.ndarray, quality: int = 80) -> bytes:
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        return b""
    return buf.tobytes()


def draw_overlay(
    frame: np.ndarray,
    bbox: tuple[int, int, int, int],
    label: str,
    *,
    is_faulty: bool = False,
) -> None:
    color = (0, 0, 255) if is_faulty else (0, 200, 0)  # BGR
    x1, y1, x2, y2 = bbox
    thickness = 3 if is_faulty else 2
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)

    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
    cv2.rectangle(frame, (x1, y1 - th - 8), (x1 + tw + 6, y1), color, -1)
    cv2.putText(
        frame,
        label,
        (x1 + 3, y1 - 5),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )
