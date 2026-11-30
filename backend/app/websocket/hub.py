import asyncio
from collections import defaultdict
from typing import Any

from fastapi import WebSocket


class EventHub:
    def __init__(self) -> None:
        self._global_clients: set[WebSocket] = set()
        self._run_clients: dict[str, set[WebSocket]] = defaultdict(set)
        self._loop: asyncio.AbstractEventLoop | None = None

    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    async def connect_live(self, ws: WebSocket) -> None:
        await ws.accept()
        self._loop = asyncio.get_running_loop()
        self._global_clients.add(ws)

    def disconnect_live(self, ws: WebSocket) -> None:
        self._global_clients.discard(ws)

    async def connect_run(self, run_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self._loop = asyncio.get_running_loop()
        self._run_clients[run_id].add(ws)

    def disconnect_run(self, run_id: str, ws: WebSocket) -> None:
        self._run_clients[run_id].discard(ws)

    async def broadcast(self, run_id: str | None, payload: dict[str, Any]) -> None:
        targets = list(self._global_clients)
        if run_id:
            targets.extend(self._run_clients.get(run_id, ()))

        for ws in targets:
            try:
                await ws.send_json(payload)
            except Exception:
                self._global_clients.discard(ws)
                if run_id:
                    self._run_clients[run_id].discard(ws)

    def emit_sync(self, run_id: str | None, payload: dict[str, Any]) -> None:
        if self._loop and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(self.broadcast(run_id, payload), self._loop)


hub = EventHub()
