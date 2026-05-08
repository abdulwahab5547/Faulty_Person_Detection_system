from __future__ import annotations

import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from loguru import logger

from app.pipeline.event_bus import event_bus

router = APIRouter()


@router.websocket("/ws")
async def ws_events(websocket: WebSocket) -> None:
    await websocket.accept()
    queue = event_bus.subscribe()
    logger.info("ws client connected")
    try:
        await websocket.send_json({"type": "hello"})
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=20.0)
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "ping"})
                continue
            await websocket.send_json(event)
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.warning(f"ws error: {e}")
    finally:
        event_bus.unsubscribe(queue)
        logger.info("ws client disconnected")
