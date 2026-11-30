import asyncio
import json
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Set

logger = logging.getLogger("orderflow.ws")

router = APIRouter(tags=["WebSocket Streaming"])


class WebSocketHub:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"WebSocket client connected. Active connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)
        logger.info(f"WebSocket client disconnected. Remaining: {len(self.active_connections)}")

    async def broadcast(self, data: dict):
        if not self.active_connections:
            return
        payload = json.dumps(data)
        disconnected = set()
        for conn in self.active_connections:
            try:
                await conn.send_text(payload)
            except Exception:
                disconnected.add(conn)
        for dead in disconnected:
            self.active_connections.discard(dead)


ws_hub = WebSocketHub()


@router.websocket("/ws/stream")
async def websocket_stream_endpoint(websocket: WebSocket):
    await ws_hub.connect(websocket)
    try:
        while True:
            # Keep alive and receive any client subscriptions
            msg = await websocket.receive_text()
            # Respond to ping
            if msg == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        ws_hub.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket stream error: {e}")
        ws_hub.disconnect(websocket)
