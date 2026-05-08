from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Person, Sighting
from app.db.schemas import FaultyUpdate, PersonOut, SightingOut
from app.pipeline.event_bus import event_bus

router = APIRouter(prefix="/api/persons", tags=["persons"])


@router.get("", response_model=list[PersonOut])
def list_persons(
    db: Session = Depends(get_db),
    faulty_only: bool = Query(default=False),
    limit: int = Query(default=100, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[Person]:
    stmt = select(Person)
    if faulty_only:
        stmt = stmt.where(Person.is_faulty.is_(True))
    stmt = stmt.order_by(desc(Person.last_seen_at)).limit(limit).offset(offset)
    return list(db.execute(stmt).scalars())


@router.get("/{person_id}", response_model=PersonOut)
def get_person(person_id: int, db: Session = Depends(get_db)) -> Person:
    p = db.get(Person, person_id)
    if p is None:
        raise HTTPException(404, "person not found")
    return p


@router.get("/{person_id}/sightings", response_model=list[SightingOut])
def list_sightings(
    person_id: int,
    db: Session = Depends(get_db),
    limit: int = Query(default=200, le=1000),
) -> list[Sighting]:
    if db.get(Person, person_id) is None:
        raise HTTPException(404, "person not found")
    stmt = (
        select(Sighting)
        .where(Sighting.person_id == person_id)
        .order_by(desc(Sighting.entered_at))
        .limit(limit)
    )
    return list(db.execute(stmt).scalars())


@router.patch("/{person_id}/faulty", response_model=PersonOut)
def update_faulty(
    person_id: int,
    payload: FaultyUpdate,
    db: Session = Depends(get_db),
) -> Person:
    p = db.get(Person, person_id)
    if p is None:
        raise HTTPException(404, "person not found")
    p.is_faulty = payload.is_faulty
    p.faulty_reason = payload.faulty_reason if payload.is_faulty else None
    p.faulty_marked_at = datetime.now(tz=timezone.utc) if payload.is_faulty else None
    db.commit()
    db.refresh(p)
    event_bus.publish(
        {
            "type": "person_faulty_updated",
            "person_id": p.id,
            "public_uid": str(p.public_uid),
            "is_faulty": p.is_faulty,
        }
    )
    return p


@router.get("/stats/summary")
def stats_summary(db: Session = Depends(get_db)) -> dict:
    total = db.scalar(select(func.count()).select_from(Person)) or 0
    faulty = (
        db.scalar(
            select(func.count()).select_from(Person).where(Person.is_faulty.is_(True))
        )
        or 0
    )
    sightings = db.scalar(select(func.count()).select_from(Sighting)) or 0
    return {"total_persons": total, "faulty_persons": faulty, "total_sightings": sightings}
