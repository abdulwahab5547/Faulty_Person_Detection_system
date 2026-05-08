from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import torch
from loguru import logger

from app.config import settings


class BodyEmbedder:
    """OSNet-AIN x1.0 person Re-ID embedder via torchreid (512-d).

    If `REID_WEIGHTS` env var points to a downloaded MSMT17 checkpoint,
    those weights are loaded — otherwise the model is left at its default
    initialization (you'll get a working but less discriminative embedding).
    """

    INPUT_SIZE = (256, 128)  # H, W expected by OSNet
    MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)

    def __init__(self) -> None:
        try:
            from torchreid.reid.utils import FeatureExtractor  # newer (>=1.x)
        except ImportError:
            from torchreid.utils import FeatureExtractor  # older (0.2.x)

        weights = settings.reid_weights or ""
        weights_path = weights if weights and Path(weights).is_file() else ""
        logger.info(
            f"Loading TorchReID model {settings.reid_model} on {settings.device}"
            f"{f' with weights {weights_path}' if weights_path else ' (default init)'}"
        )
        self.extractor = FeatureExtractor(
            model_name=settings.reid_model,
            model_path=weights_path,
            device=settings.device,
            verbose=False,
        )

    @torch.no_grad()
    def embed_crop(self, person_crop: np.ndarray) -> np.ndarray | None:
        if person_crop is None or person_crop.size == 0:
            return None
        h, w = person_crop.shape[:2]
        if h < 32 or w < 16:
            return None
        # Extractor accepts BGR ndarrays directly (a list of images).
        feats = self.extractor([person_crop])  # tensor (1, 512)
        emb = feats[0].detach().cpu().numpy().astype(np.float32)
        # L2 normalize for cosine similarity in pgvector
        n = np.linalg.norm(emb)
        if n > 0:
            emb = emb / n
        return emb
