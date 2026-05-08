"""Per-camera latest-frame broker.

Each CameraWorker writes its annotated JPEG bytes to a single-slot store
keyed by camera_id. MJPEG consumers read the latest frame at their own
pace. We deliberately do NOT queue frames: if a consumer is slow, it
just gets the most recent frame, never falls behind.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass


@dataclass
class _Slot:
    jpeg: bytes | None = None
    version: int = 0
    updated_at: float = 0.0


class FrameBroker:
    def __init__(self) -> None:
        self._slots: dict[int, _Slot] = {}
        self._cond = threading.Condition()

    def publish(self, camera_id: int, jpeg: bytes) -> None:
        with self._cond:
            slot = self._slots.setdefault(camera_id, _Slot())
            slot.jpeg = jpeg
            slot.version += 1
            slot.updated_at = time.time()
            self._cond.notify_all()

    def latest(self, camera_id: int) -> tuple[bytes | None, int]:
        with self._cond:
            slot = self._slots.get(camera_id)
            if slot is None:
                return None, 0
            return slot.jpeg, slot.version

    def wait_for_new(
        self, camera_id: int, last_version: int, timeout: float = 5.0
    ) -> tuple[bytes | None, int]:
        """Block until a frame newer than `last_version` is published, or timeout."""
        deadline = time.time() + timeout
        with self._cond:
            while True:
                slot = self._slots.get(camera_id)
                if slot and slot.version > last_version and slot.jpeg is not None:
                    return slot.jpeg, slot.version
                remaining = deadline - time.time()
                if remaining <= 0:
                    return (slot.jpeg if slot else None, slot.version if slot else 0)
                self._cond.wait(timeout=remaining)


frame_broker = FrameBroker()
