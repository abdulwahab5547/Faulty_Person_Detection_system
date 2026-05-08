from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from loguru import logger

from app.config import settings


@dataclass
class FaceResult:
    bbox: tuple[int, int, int, int]
    embedding: np.ndarray   # 512-d, L2-normalized
    det_score: float


class FaceEmbedder:
    """InsightFace `buffalo_l` (RetinaFace + ArcFace R100, 512-d).

    The first call downloads weights (~250MB) into ~/.insightface.
    """

    def __init__(self) -> None:
        from insightface.app import FaceAnalysis

        providers = (
            ["CUDAExecutionProvider", "CPUExecutionProvider"]
            if settings.device == "cuda"
            else ["CPUExecutionProvider"]
        )
        logger.info(
            f"Loading InsightFace ({settings.insightface_model}) with providers {providers}"
        )
        self.app = FaceAnalysis(name=settings.insightface_model, providers=providers)
        self.app.prepare(ctx_id=0 if settings.device == "cuda" else -1, det_size=(640, 640))

    def embed_crop(self, person_crop: np.ndarray) -> FaceResult | None:
        """Return the highest-quality face embedding inside the crop, or None."""
        if person_crop is None or person_crop.size == 0:
            return None
        faces = self.app.get(person_crop)
        if not faces:
            return None
        # Pick largest face
        def _area(f) -> float:
            x1, y1, x2, y2 = f.bbox
            return (x2 - x1) * (y2 - y1)

        f = max(faces, key=_area)
        x1, y1, x2, y2 = (int(v) for v in f.bbox)
        side = min(x2 - x1, y2 - y1)
        if side < settings.min_face_size:
            return None
        emb = f.normed_embedding.astype(np.float32)
        return FaceResult(bbox=(x1, y1, x2, y2), embedding=emb, det_score=float(f.det_score))
