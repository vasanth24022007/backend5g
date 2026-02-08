"""
WebSocket endpoint: broadcasts simulated vitals and ambulance locations.
Supports 4G (latency + packet drop) vs 5G (low latency) via query param.
"""
import asyncio
import json
import random
import time
from typing import Set

from fastapi import WebSocket, WebSocketDisconnect

from app.config import settings
from app.simulator import generate_vitals, get_ambulance_positions


# 4G: higher base latency (ms) and packet drop probability
LATENCY_4G_MS = (80, 250)
PACKET_DROP_4G = 0.08

# 5G URLLC: low latency, no drop
LATENCY_5G_MS = (5, 25)
PACKET_DROP_5G = 0.0


class ConnectionManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)

    async def broadcast_json(self, data: dict):
        """Send to all connected clients."""
        msg = json.dumps(data, default=str)
        dead = set()
        for ws in self.active_connections:
            try:
                await ws.send_text(msg)
            except Exception:
                dead.add(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


def _get_latency_and_drop(is_5g: bool) -> tuple[float, bool]:
    """Returns (latency_ms, should_drop)."""
    if is_5g:
        return random.uniform(*LATENCY_5G_MS), random.random() < PACKET_DROP_5G
    return random.uniform(*LATENCY_4G_MS), random.random() < PACKET_DROP_4G


async def run_broadcast_loop(is_5g: bool = True):
    """
    Loop: every broadcast_interval, generate vitals + locations,
    optionally drop (4G), then broadcast.
    """
    while True:
        start = time.perf_counter()
        latency_ms, should_drop = _get_latency_and_drop(is_5g)
        if not manager.active_connections:
            await asyncio.sleep(settings.broadcast_interval)
            continue
        if should_drop:
            # Simulate packet loss: skip this tick
            await asyncio.sleep(settings.broadcast_interval)
            continue
        vitals_list = []
        all_alerts = []
        for i in range(settings.num_patients):
            payload, alerts = generate_vitals(i, latency_ms)
            vitals_list.append(payload.model_dump(mode="json"))
            all_alerts.extend(a.model_dump(mode="json") for a in alerts)
        locations = [loc.model_dump(mode="json") for loc in get_ambulance_positions()]
        await manager.broadcast_json({
            "type": "update",
            "vitals": vitals_list,
            "ambulances": locations,
            "alerts": all_alerts,
            "network_mode": "5g" if is_5g else "4g",
            "latency_ms": round(latency_ms, 2),
        })
        elapsed = time.perf_counter() - start
        await asyncio.sleep(max(0, settings.broadcast_interval - elapsed))


# Global task and current mode so WebSocket can toggle
_broadcast_task: asyncio.Task | None = None
_current_5g = True


async def ensure_broadcast_task(is_5g: bool):
    global _broadcast_task, _current_5g
    _current_5g = is_5g
    if _broadcast_task is not None:
        _broadcast_task.cancel()
        try:
            await _broadcast_task
        except asyncio.CancelledError:
            pass
    _broadcast_task = asyncio.create_task(run_broadcast_loop(is_5g))


async def websocket_endpoint(websocket: WebSocket, network_mode: str = "5g"):
    """
    WebSocket: ?network_mode=4g or 5g.
    Client can send { "network_mode": "4g" } or "5g" to switch.
    """
    await manager.connect(websocket)
    is_5g = network_mode.lower() == "5g"
    await ensure_broadcast_task(is_5g)
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = json.loads(raw)
                if data.get("network_mode") in ("4g", "5g"):
                    await ensure_broadcast_task(data["network_mode"] == "5g")
            except (json.JSONDecodeError, KeyError):
                pass
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket)
