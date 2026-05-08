"""Seed two cameras for development.

Usage:
    python scripts/seed_cameras.py
    python scripts/seed_cameras.py --cam2 http://192.168.1.42:4747/video
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sqlalchemy import select  # noqa: E402

from app.db.database import SessionLocal  # noqa: E402
from app.db.models import Camera  # noqa: E402


def upsert(db, name: str, source_url: str, location: str | None) -> Camera:
    cam = db.execute(select(Camera).where(Camera.name == name)).scalar_one_or_none()
    if cam is None:
        cam = Camera(name=name, source_url=source_url, location=location, is_active=True)
        db.add(cam)
    else:
        cam.source_url = source_url
        cam.location = location
        cam.is_active = True
    return cam


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cam1", default="0", help="webcam index or URL (default: 0)")
    ap.add_argument(
        "--cam2",
        default="http://192.168.1.42:4747/video",
        help="DroidCam URL (default: http://192.168.1.42:4747/video)",
    )
    args = ap.parse_args()

    with SessionLocal() as db:
        c1 = upsert(db, "Webcam", args.cam1, "Front")
        c2 = upsert(db, "Phone-1", args.cam2, "Back")
        db.commit()
        print(f"camera 1: id={c1.id} source={c1.source_url}")
        print(f"camera 2: id={c2.id} source={c2.source_url}")


if __name__ == "__main__":
    main()
