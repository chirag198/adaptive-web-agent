"""WebSocket endpoint for live session events."""
from __future__ import annotations

import asyncio
import json
import uuid
from collections import defaultdict

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from src.utils.auth import decode_token
from src.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


class ConnectionManager:
    def __init__(self) -> None:
        self._conns: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, session_id: str, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._conns[session_id].add(ws)

    async def disconnect(self, session_id: str, ws: WebSocket) -> None:
        async with self._lock:
            self._conns[session_id].discard(ws)
            if not self._conns[session_id]:
                self._conns.pop(session_id, None)

    async def broadcast(self, session_id: str, message: dict) -> None:
        async with self._lock:
            connections = list(self._conns.get(session_id, ()))
        payload = json.dumps(message, default=str)
        for ws in connections:
            try:
                await ws.send_text(payload)
            except Exception:
                pass


manager = ConnectionManager()


@router.websocket("/ws/sessions/{session_id}")
async def session_ws(
    websocket: WebSocket,
    session_id: uuid.UUID,
    token: str = Query(...),
):
    try:
        decode_token(token, expected_type="access")
    except Exception:
        await websocket.close(code=4401)
        return

    sid = str(session_id)
    await manager.connect(sid, websocket)
    try:
        await websocket.send_json({"type": "connected", "session_id": sid})
        while True:
            msg = await websocket.receive_text()
            try:
                data = json.loads(msg)
            except json.JSONDecodeError:
                continue
            # Echo intervention responses back to broadcast
            await manager.broadcast(sid, {"type": "client_message", "data": data})
    except WebSocketDisconnect:
        await manager.disconnect(sid, websocket)
