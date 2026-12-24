import hmac
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional

from fastapi import Header, HTTPException, Request

from app.config import get_settings


def verify_ingest_key(x_ingest_key: Optional[str] = Header(default=None)) -> None:
    """Constant-time verification for internal ingestor calls."""
    settings = get_settings()
    expected = settings.internal_ingest_key
    if not expected:
        raise HTTPException(status_code=500, detail="Ingest key not configured")
    if not x_ingest_key or not hmac.compare_digest(x_ingest_key, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing X-Ingest-Key")


def verify_api_token(
    x_api_key: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
) -> None:
    """
    Verify API access token on protected endpoints when API_ACCESS_TOKEN is configured.
    Accepts either `X-API-Key: <token>` or `Authorization: Bearer <token>`.
    """
    settings = get_settings()
    expected = settings.api_access_token
    if not expected:
        if settings.environment == "production":
            raise HTTPException(status_code=500, detail="API_ACCESS_TOKEN must be set in production")
        return

    provided = x_api_key
    if not provided and authorization and authorization.lower().startswith("bearer "):
        provided = authorization[7:].strip()

    if not provided or not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")


class SlidingWindowRateLimiter:
    """Simple in-memory per-IP sliding-window rate limiter."""

    def __init__(self, max_requests: int = 120, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, request: Request, limit_override: Optional[int] = None) -> None:
        client_ip = request.client.host if request.client else "unknown"
        key = f"{client_ip}:{request.url.path}"
        now = time.monotonic()
        dq = self._hits[key]
        while dq and (now - dq[0]) > self.window_seconds:
            dq.popleft()
        limit = limit_override or self.max_requests
        if len(dq) >= limit:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
        dq.append(now)


rate_limiter = SlidingWindowRateLimiter(max_requests=120, window_seconds=60)
ai_rate_limiter = SlidingWindowRateLimiter(max_requests=20, window_seconds=60)
