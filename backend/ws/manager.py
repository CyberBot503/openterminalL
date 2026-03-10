"""
WebSocket connection manager for real-time data streaming.
Uses Finnhub API for live ticker quotes.
"""
from __future__ import annotations

import asyncio
import json
import os
from typing import Any, Dict, List, Optional

import httpx
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()

FINNHUB_KEY = os.getenv("FINNHUB_API_KEY", "")
FINNHUB_BASE = "https://finnhub.io/api/v1"

_TICKER_SYMBOLS = ["SPY", "QQQ", "DIA", "IWM", "GLD", "TLT"]


async def _finnhub_quote(client: httpx.AsyncClient, symbol: str) -> dict | None:
    """Fetch a single quote from Finnhub."""
    try:
        r = await client.get(
            f"{FINNHUB_BASE}/quote",
            params={"symbol": symbol, "token": FINNHUB_KEY},
        )
        r.raise_for_status()
        d = r.json()
        if d and d.get("c"):
            return {
                "ticker": symbol,
                "price": round(d["c"], 2),
                "change": round(d.get("d", 0) or 0, 2),
                "change_percent": round(d.get("dp", 0) or 0, 2),
                "volume": 0,
            }
    except Exception:
        pass
    return None


class ConnectionManager:
    """Manages active WebSocket connections and broadcasts."""

    def __init__(self):
        self.active: List[WebSocket] = []
        self._streaming = False
        self._task: Optional[asyncio.Task] = None

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)
        if not self._streaming:
            self._streaming = True
            self._task = asyncio.create_task(self._stream_loop())

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)
        if not self.active and self._task:
            self._streaming = False
            self._task.cancel()
            self._task = None

    async def broadcast(self, data: Dict[str, Any]):
        message = json.dumps(data)
        disconnected = []
        for ws in self.active:
            try:
                await ws.send_text(message)
            except Exception:
                disconnected.append(ws)
        for ws in disconnected:
            if ws in self.active:
                self.active.remove(ws)

    async def _stream_loop(self):
        """Stream live market data from Finnhub every 10 seconds."""
        while self._streaming:
            try:
                updates = []
                async with httpx.AsyncClient(timeout=httpx.Timeout(10.0)) as client:
                    tasks = [_finnhub_quote(client, sym) for sym in _TICKER_SYMBOLS]
                    results = await asyncio.gather(*tasks, return_exceptions=True)
                    for r in results:
                        if isinstance(r, dict):
                            updates.append(r)

                if updates:
                    await self.broadcast({"type": "ticker_update", "data": updates})

            except asyncio.CancelledError:
                break
            except Exception:
                pass

            await asyncio.sleep(10)


manager = ConnectionManager()


@router.websocket("/live")
async def websocket_endpoint(ws: WebSocket):
    """WebSocket endpoint for live market data."""
    await manager.connect(ws)
    try:
        while True:
            data = await ws.receive_text()
            try:
                msg = json.loads(data)
                if msg.get("type") == "ping":
                    await ws.send_text(json.dumps({"type": "pong"}))
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        manager.disconnect(ws)
