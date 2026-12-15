"""Thread-safe in-memory sliding-window rate limiter."""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from dataclasses import dataclass

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.auth import hash_api_key


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    reset_seconds: int


class SlidingWindowRateLimiter:
    """In-memory per-bucket sliding window counter."""

    def __init__(self, limit: int, window_seconds: int) -> None:
        self.limit = max(1, limit)
        self.window_seconds = max(1, window_seconds)
        self._buckets: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, bucket: str, now: float | None = None) -> RateLimitResult:
        current = time.monotonic() if now is None else now
        cutoff = current - self.window_seconds

        with self._lock:
            dq = self._buckets.setdefault(bucket, deque())
            while dq and dq[0] <= cutoff:
                dq.popleft()

            if len(dq) >= self.limit:
                reset_sec = max(1, math.ceil(self.window_seconds - (current - dq[0])))
                return RateLimitResult(
                    allowed=False,
                    limit=self.limit,
                    remaining=0,
                    reset_seconds=reset_sec,
                )

            dq.append(current)
            remaining = max(0, self.limit - len(dq))
            reset_sec = max(1, math.ceil(self.window_seconds - (current - dq[0])))
            return RateLimitResult(
                allowed=True,
                limit=self.limit,
                remaining=remaining,
                reset_seconds=reset_sec,
            )


def _bucket_for_request(request: Request) -> str:
    raw_key = request.headers.get("x-api-key")
    if raw_key and raw_key.strip():
        return f"key:{hash_api_key(raw_key.strip())[:8]}"
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        client_ip = forwarded_for.split(",")[0].strip()
    else:
        client_ip = request.client.host if request.client else "unknown"
    return f"ip:{client_ip}"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Apply sliding-window rate limits and attach X-RateLimit headers."""

    async def dispatch(self, request: Request, call_next) -> Response:
        limiter: SlidingWindowRateLimiter = request.app.state.rate_limiter
        bucket = _bucket_for_request(request)
        result = limiter.check(bucket)

        if not result.allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Retry later."},
                headers={
                    "Retry-After": str(result.reset_seconds),
                    "X-RateLimit-Limit": str(result.limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(result.reset_seconds),
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(result.limit)
        response.headers["X-RateLimit-Remaining"] = str(result.remaining)
        response.headers["X-RateLimit-Reset"] = str(result.reset_seconds)
        return response
