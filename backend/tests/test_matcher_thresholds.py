"""Pure-logic threshold checks (no DB / no models)."""
import numpy as np

from app.config import settings


def cos(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def test_face_threshold_matches_self() -> None:
    rng = np.random.default_rng(0)
    v = rng.normal(size=512).astype(np.float32)
    v = v / np.linalg.norm(v)
    assert cos(v, v) >= settings.face_match_threshold


def test_face_threshold_rejects_random() -> None:
    rng = np.random.default_rng(1)
    a = rng.normal(size=512).astype(np.float32)
    b = rng.normal(size=512).astype(np.float32)
    a /= np.linalg.norm(a)
    b /= np.linalg.norm(b)
    # Two random unit vectors in 512-d are near-orthogonal — well below 0.55.
    assert cos(a, b) < settings.face_match_threshold
