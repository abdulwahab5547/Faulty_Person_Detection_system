from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Alert
from app.db.schemas import AlertOut

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertOut])
def list_alerts(
    db: Session = Depends(get_db),
    unack_only: bool = Query(default=False),
    limit: int = Query(default=200, le=1000),
) -> list[Alert]:
    stmt = select(Alert)
    if unack_only:
        stmt = stmt.where(Alert.acknowledged.is_(False))
    stmt = stmt.order_by(desc(Alert.triggered_at)).limit(limit)
    return list(db.execute(stmt).scalars())


@router.post("/{alert_id}/ack", response_model=AlertOut)
def ack_alert(alert_id: int, db: Session = Depends(get_db)) -> Alert:
    a = db.get(Alert, alert_id)
    if a is None:
        raise HTTPException(404, "alert not found")
    a.acknowledged = True
    a.ack_at = datetime.now(tz=timezone.utc)
    db.commit()
    db.refresh(a)
    return a
