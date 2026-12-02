import hmac
import time
from collections import defaultdict, deque

from fastapi import Header, HTTPException, Request, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from app.core.config import get_settings


def require_admin(x_admin_password: str | None = Header(default=None)) -> None:
    """Enforce X-Admin-Password when ADMIN_PASSWORD is configured in environment."""
    expected = get_settings().admin_password.strip()
    if not expected:
        return
    if not x_admin_password or not hmac.compare_digest(x_admin_password, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Admin-Password header.",
        )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach standard HTTP hardening headers across all responses."""

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        if request.url.path.startswith(("/api/v1/auth", "/api/v1/integrations")):
            response.headers.setdefault("Cache-Control", "no-store")
        return response


class SlidingWindowRateLimiter:
    """In-memory per-IP rate limiter for mutating scenario and gateway endpoints."""

    def __init__(self, max_requests: int = 30, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        self._hits.clear()

    def allow(self, key: str) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        bucket = self._hits[key]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            retry_after = max(1, int(self.window_seconds - (now - bucket[0])))
            return False, retry_after
        bucket.append(now)
        return True, 0


rate_limiter = SlidingWindowRateLimiter()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Apply sliding-window rate limits to POST scenario, gateway, and auth routes."""

    _LIMITED_PREFIXES = ("/api/v1/scenarios/", "/api/v1/gateway/", "/api/v1/auth/")

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.method == "POST" and request.url.path.startswith(self._LIMITED_PREFIXES):
            client_ip = request.client.host if request.client else "unknown"
            allowed, retry_after = rate_limiter.allow(f"{client_ip}:{request.url.path}")
            if not allowed:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Rate limit exceeded. Retry shortly."},
                    headers={"Retry-After": str(retry_after)},
                )
        return await call_next(request)
