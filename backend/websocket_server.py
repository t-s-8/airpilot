"""WebSocket connection registry with origin checks and safe JSON broadcasts."""

from __future__ import annotations

import asyncio
import contextlib
import time
from typing import Any

from fastapi import WebSocket

from backend.config import ALLOWED_WS_ORIGINS
from backend.logging_config import get_logger
from backend.models import EventEnvelope

logger = get_logger("ws")


def is_allowed_origin(origin: str | None) -> bool:
    """Allow loopback origins (and no-origin native/test clients)."""
    if origin is None or origin == "":
        return True
    if origin in ALLOWED_WS_ORIGINS:
        return True
    return origin.startswith("http://127.0.0.1:") or origin.startswith("http://localhost:")


class WebSocketHub:
    """Manages active UI WebSocket clients and thread-safe event broadcasting."""

    def __init__(self) -> None:
        self._clients: set[WebSocket] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    @property
    def client_count(self) -> int:
        return len(self._clients)

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._clients.add(ws)
        logger.info(f"Client connected (total={len(self._clients)})")

    def disconnect(self, ws: WebSocket) -> None:
        self._clients.discard(ws)
        logger.info(f"Client disconnected (total={len(self._clients)})")

    async def send_event(
        self,
        ws: WebSocket,
        event_type: str,
        payload: dict[str, Any],
    ) -> None:
        env = EventEnvelope(
            type=event_type,  # type: ignore[arg-type]
            timestamp_ms=int(time.time() * 1000),
            payload=payload,
        )
        await ws.send_json(env.model_dump(mode="json"))

    async def broadcast(self, event_type: str, payload: dict[str, Any]) -> None:
        if not self._clients:
            return
        env = EventEnvelope(
            type=event_type,  # type: ignore[arg-type]
            timestamp_ms=int(time.time() * 1000),
            payload=payload,
        )
        data = env.model_dump(mode="json")
        dead: list[WebSocket] = []
        for ws in list(self._clients):
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._clients.discard(ws)

    def broadcast_threadsafe(self, event_type: str, payload: dict[str, Any]) -> None:
        """Schedule a broadcast from camera/source background threads."""
        loop = self._loop
        if loop is None or loop.is_closed() or not self._clients:
            return
        with contextlib.suppress(RuntimeError):
            asyncio.run_coroutine_threadsafe(self.broadcast(event_type, payload), loop)
