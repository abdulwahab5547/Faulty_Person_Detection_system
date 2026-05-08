"""One-time model download. Safe to re-run.

- YOLOv8x weights download lazily on first `YOLO('yolov8x.pt')` call.
- InsightFace `buffalo_l` downloads on first `FaceAnalysis(...).prepare(...)` call.
- TorchReID OSNet weights initialize from defaults; if you point REID_WEIGHTS to
  a downloaded MSMT17 checkpoint, it loads those instead.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import settings  # noqa: E402


def main() -> None:
    print(f"Device: {settings.device}")

    print("→ pulling YOLO model...")
    from ultralytics import YOLO

    YOLO(settings.yolo_model)

    print("→ pulling InsightFace model...")
    from insightface.app import FaceAnalysis

    providers = (
        ["CUDAExecutionProvider", "CPUExecutionProvider"]
        if settings.device == "cuda"
        else ["CPUExecutionProvider"]
    )
    fa = FaceAnalysis(name=settings.insightface_model, providers=providers)
    fa.prepare(ctx_id=0 if settings.device == "cuda" else -1, det_size=(640, 640))

    print("→ initializing TorchReID OSNet...")
    try:
        from torchreid.reid.utils import FeatureExtractor
    except ImportError:
        from torchreid.utils import FeatureExtractor

    FeatureExtractor(
        model_name=settings.reid_model,
        model_path=settings.reid_weights or "",
        device=settings.device,
        verbose=False,
    )

    print("All models ready.")


if __name__ == "__main__":
    main()
