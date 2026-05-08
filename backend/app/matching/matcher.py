from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import numpy as np
from loguru import logger
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.db.database import SessionLocal
from app.db.models import Alert, BodyEmbedding, FaceEmbedding, Person, Sighting
from app.embedding.body_embedder import BodyEmbedder
from app.embedding.face_embedder import FaceEmbedder
from app.pipeline.event_bus import event_bus
from app.utils.images import crop_bbox, save_thumbnail


# ---------- Lazy singletons ----------
_face_embedder: FaceEmbedder | None = None
_body_embedder: BodyEmbedder | None = None
_emb_lock = threading.Lock()


def _get_face_embedder() -> FaceEmbedder:
    global _face_embedder
    if _face_embedder is None:
        with _emb_lock:
            if _face_embedder is None:
                _face_embedder = FaceEmbedder()
    return _face_embedder


def _get_body_embedder() -> BodyEmbedder:
    global _body_embedder
    if _body_embedder is None:
        with _emb_lock:
            if _body_embedder is None:
                _body_embedder = BodyEmbedder()
    return _body_embedder


# ---------- Matching ----------

@dataclass
class MatchResult:
    person_id: int
    public_uid: str
    is_faulty: bool
    score: float
    modality: str  # 'face' | 'body' | 'new'


def _search_face(db: Session, embedding: np.ndarray) -> tuple[int, float] | None:
    sql = text(
        """
        SELECT person_id, 1 - (embedding <=> CAST(:vec AS vector)) AS sim
        FROM face_embeddings
        ORDER BY embedding <=> CAST(:vec AS vector)
        LIMIT 1
        """
    )
    row = db.execute(sql, {"vec": embedding.tolist()}).first()
    if row is None:
        return None
    return int(row[0]), float(row[1])


def _search_body(
    db: Session, embedding: np.ndarray, recent_after: datetime
) -> tuple[int, float] | None:
    sql = text(
        """
        SELECT be.person_id, 1 - (be.embedding <=> CAST(:vec AS vector)) AS sim
        FROM body_embeddings be
        JOIN persons p ON p.id = be.person_id
        WHERE p.last_seen_at >= :recent_after
        ORDER BY be.embedding <=> CAST(:vec AS vector)
        LIMIT 1
        """
    )
    row = db.execute(
        sql, {"vec": embedding.tolist(), "recent_after": recent_after}
    ).first()
    if row is None:
        return None
    return int(row[0]), float(row[1])


def _match_or_create(
    db: Session,
    *,
    camera_id: int,
    track_id: int | None,
    frame: np.ndarray,
    bbox: tuple[int, int, int, int],
    face_emb: np.ndarray | None,
    body_emb: np.ndarray | None,
    face_score: float | None,
    face_crop: np.ndarray | None,
    body_crop: np.ndarray,
) -> MatchResult:
    now = datetime.now(tz=timezone.utc)
    matched_person_id: int | None = None
    score = 0.0
    modality = "new"

    if face_emb is not None:
        hit = _search_face(db, face_emb)
        if hit and hit[1] >= settings.face_match_threshold:
            matched_person_id = hit[0]
            score = hit[1]
            modality = "face"

    if matched_person_id is None and body_emb is not None:
        recent_after = now - timedelta(minutes=settings.body_match_recent_minutes)
        hit = _search_body(db, body_emb, recent_after)
        if hit and hit[1] >= settings.body_match_threshold:
            matched_person_id = hit[0]
            score = hit[1]
            modality = "body"

    if matched_person_id is None:
        face_thumb_path = (
            save_thumbnail(face_crop, settings.faces_dir, prefix="face_")
            if face_crop is not None
            else None
        )
        body_thumb_path = save_thumbnail(body_crop, settings.bodies_dir, prefix="body_")

        person = Person(
            first_seen_at=now,
            last_seen_at=now,
            first_seen_camera=camera_id,
            face_thumb_path=face_thumb_path,
            body_thumb_path=body_thumb_path,
            sighting_count=1,
        )
        db.add(person)
        db.flush()
        if face_emb is not None:
            db.add(
                FaceEmbedding(
                    person_id=person.id,
                    embedding=face_emb.tolist(),
                    quality=face_score,
                )
            )
        if body_emb is not None:
            db.add(BodyEmbedding(person_id=person.id, embedding=body_emb.tolist()))

        sighting = Sighting(
            person_id=person.id,
            camera_id=camera_id,
            entered_at=now,
            track_id=track_id,
            frame_thumb=save_thumbnail(
                crop_bbox(frame, bbox, pad=20),
                settings.sightings_dir,
                prefix=f"cam{camera_id}_",
            ),
            match_score=None,
            match_modality="new",
        )
        db.add(sighting)
        db.commit()
        db.refresh(person)

        event_bus.publish(
            {
                "type": "person_created",
                "person_id": person.id,
                "public_uid": str(person.public_uid),
                "camera_id": camera_id,
                "first_seen_at": person.first_seen_at.isoformat(),
            }
        )
        return MatchResult(
            person_id=person.id,
            public_uid=str(person.public_uid),
            is_faulty=False,
            score=0.0,
            modality="new",
        )

    # Existing match: extend record
    person = db.get(Person, matched_person_id)
    person.last_seen_at = now
    person.sighting_count = (person.sighting_count or 0) + 1
    if face_emb is not None and face_score is not None and face_score >= 0.6:
        db.add(
            FaceEmbedding(
                person_id=person.id,
                embedding=face_emb.tolist(),
                quality=face_score,
            )
        )
    if body_emb is not None and modality == "body":
        db.add(BodyEmbedding(person_id=person.id, embedding=body_emb.tolist()))

    sighting = Sighting(
        person_id=person.id,
        camera_id=camera_id,
        entered_at=now,
        track_id=track_id,
        frame_thumb=save_thumbnail(
            crop_bbox(frame, bbox, pad=20),
            settings.sightings_dir,
            prefix=f"cam{camera_id}_",
        ),
        match_score=score,
        match_modality=modality,
    )
    db.add(sighting)
    db.flush()

    if person.is_faulty:
        alert = Alert(person_id=person.id, sighting_id=sighting.id)
        db.add(alert)
        db.commit()
        event_bus.publish(
            {
                "type": "faulty_alert",
                "person_id": person.id,
                "public_uid": str(person.public_uid),
                "camera_id": camera_id,
                "alert_id": alert.id,
                "score": score,
                "modality": modality,
                "triggered_at": alert.triggered_at.isoformat(),
            }
        )
    else:
        db.commit()
        event_bus.publish(
            {
                "type": "person_seen",
                "person_id": person.id,
                "public_uid": str(person.public_uid),
                "camera_id": camera_id,
                "score": score,
                "modality": modality,
            }
        )

    return MatchResult(
        person_id=person.id,
        public_uid=str(person.public_uid),
        is_faulty=person.is_faulty,
        score=score,
        modality=modality,
    )


# ---------- Per-camera callback factory ----------

def build_on_detections_for_camera(camera_id: int):
    """Return an `on_detections(worker, frame, detections)` callable.

    The callable holds per-camera local state: a `track_id -> (person_id, public_uid, is_faulty, last_embed_frame)`
    cache so we don't re-embed the same track every frame.
    """
    track_cache: dict[int, dict] = {}
    frame_counter = {"n": 0}
    cache_lock = threading.Lock()

    def _refresh_faulty_flags() -> None:
        # Refresh `is_faulty` for cached persons every ~2 seconds to pick up dashboard updates.
        ids = [v["person_id"] for v in track_cache.values()]
        if not ids:
            return
        with SessionLocal() as db:
            stmt = select(Person.id, Person.is_faulty).where(Person.id.in_(ids))
            rows = dict(db.execute(stmt).all())
        with cache_lock:
            for tid, info in track_cache.items():
                if info["person_id"] in rows:
                    info["is_faulty"] = bool(rows[info["person_id"]])

    last_refresh = {"t": 0.0}

    def on_detections(worker, frame, detections):
        frame_counter["n"] += 1
        n = frame_counter["n"]

        if time.time() - last_refresh["t"] > 2.0:
            _refresh_faulty_flags()
            last_refresh["t"] = time.time()

        track_meta: dict[int, dict] = {}

        # Decide which detections to embed this frame
        to_embed: list = []
        for d in detections:
            if d.track_id is None:
                continue
            cached = track_cache.get(d.track_id)
            if cached is None:
                to_embed.append(d)
                continue
            # Re-embed every Nth frame to refine identity (helps once face becomes visible)
            if n - cached.get("last_embed_frame", 0) >= settings.embed_every_n_frames:
                to_embed.append(d)

        if to_embed:
            face = _get_face_embedder()
            body = _get_body_embedder()
            with SessionLocal() as db:
                for d in to_embed:
                    crop = crop_bbox(frame, d.bbox, pad=10)
                    if crop.size == 0:
                        continue
                    fr = None
                    try:
                        fr = face.embed_crop(crop)
                    except Exception as e:
                        logger.warning(f"face embed failed: {e}")
                    try:
                        body_emb = body.embed_crop(crop)
                    except Exception as e:
                        logger.warning(f"body embed failed: {e}")
                        body_emb = None

                    if fr is None and body_emb is None:
                        continue

                    face_crop = None
                    if fr is not None:
                        # fr.bbox is relative to the person crop; translate back to frame for thumb only
                        fx1, fy1, fx2, fy2 = fr.bbox
                        face_crop = crop[
                            max(0, fy1) : max(0, fy2),
                            max(0, fx1) : max(0, fx2),
                        ].copy() if fy2 > fy1 and fx2 > fx1 else None

                    try:
                        result = _match_or_create(
                            db,
                            camera_id=camera_id,
                            track_id=d.track_id,
                            frame=frame,
                            bbox=d.bbox,
                            face_emb=fr.embedding if fr else None,
                            body_emb=body_emb,
                            face_score=fr.det_score if fr else None,
                            face_crop=face_crop,
                            body_crop=crop,
                        )
                    except Exception as e:
                        logger.exception(f"match_or_create error: {e}")
                        continue

                    with cache_lock:
                        track_cache[d.track_id] = {
                            "person_id": result.person_id,
                            "public_uid_obj": _UID(result.public_uid),
                            "is_faulty": result.is_faulty,
                            "last_embed_frame": n,
                        }

        # Build track_meta for overlay
        with cache_lock:
            for d in detections:
                if d.track_id is None:
                    continue
                info = track_cache.get(d.track_id)
                if info is None:
                    continue
                track_meta[d.track_id] = {
                    "public_uid": info["public_uid_obj"],
                    "is_faulty": info["is_faulty"],
                }
        return track_meta

    return on_detections


class _UID:
    """Tiny adapter so the overlay can do `uid.hex[:8]` whether we hand it a str or UUID."""

    __slots__ = ("hex",)

    def __init__(self, s: str) -> None:
        self.hex = s.replace("-", "")
