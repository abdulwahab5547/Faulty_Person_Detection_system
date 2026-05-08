from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CameraIn(BaseModel):
    name: str
    source_url: str
    location: str | None = None
    is_active: bool = True


class CameraOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    source_url: str
    location: str | None
    is_active: bool
    created_at: datetime


class PersonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    public_uid: uuid.UUID
    first_seen_at: datetime
    last_seen_at: datetime
    first_seen_camera: int | None
    is_faulty: bool
    faulty_reason: str | None
    faulty_marked_at: datetime | None
    face_thumb_path: str | None
    body_thumb_path: str | None
    sighting_count: int


class FaultyUpdate(BaseModel):
    is_faulty: bool
    faulty_reason: str | None = Field(default=None, max_length=500)


class SightingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    person_id: int
    camera_id: int | None
    entered_at: datetime
    exited_at: datetime | None
    track_id: int | None
    frame_thumb: str | None
    match_score: float | None
    match_modality: str | None


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    person_id: int
    sighting_id: int | None
    triggered_at: datetime
    acknowledged: bool
    ack_at: datetime | None
