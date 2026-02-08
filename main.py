"""
FastAPI application: CORS, WebSocket route, health check.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from app.websocket import websocket_endpoint


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    # Cleanup if needed


app = FastAPI(
    title="5G Smart Ambulance Monitor API",
    description="WebSocket API for live patient vitals and ambulance tracking",
    version="1.0.0",
    lifespan=lifespan,
)

# Allow frontend (Vite default port)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "smart-ambulance-api"}


@app.websocket("/ws")
async def ws(websocket: WebSocket):
    """Live stream of vitals and ambulance locations. Query: ?network_mode=4g|5g"""
    query = websocket.scope.get("query_string", b"").decode()
    network_mode = "5g"
    for part in query.split("&"):
        if "=" in part:
            k, v = part.split("=", 1)
            if k == "network_mode" and v in ("4g", "5g"):
                network_mode = v
                break
    await websocket_endpoint(websocket, network_mode)
