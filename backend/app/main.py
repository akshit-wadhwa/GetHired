import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.routers import devices, health, ingest, opportunities, referrals
from app.security import rate_limiter
from app.services.websocket_manager import ws_manager

settings = get_settings()
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


is_prod = settings.environment == "production"

app = FastAPI(
    title="GetHired API",
    description="Real-time job, internship, and walk-in drive aggregator for MCA final-year students in India.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if is_prod else "/docs",
    redoc_url=None if is_prod else "/redoc",
    openapi_url=None if is_prod else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Ingest-Key", "X-API-Key"],
)


@app.middleware("http")
async def security_headers_and_rate_limit(request: Request, call_next):
    rate_limiter.check(request)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Cache-Control"] = "no-store"
    return response

app.include_router(health.router)
app.include_router(opportunities.router)
app.include_router(ingest.router)
app.include_router(referrals.router)
app.include_router(devices.router)


@app.websocket("/ws/feed")
async def websocket_feed(websocket: WebSocket):
    if settings.api_access_token:
        import hmac
        token = websocket.query_params.get("token") or websocket.headers.get("x-api-key") or ""
        if not hmac.compare_digest(token, settings.api_access_token):
            await websocket.close(code=1008)
            return

    await ws_manager.connect(websocket)
    try:
        while True:
            # Keep connection alive; ignore client pings or echo pong
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)
