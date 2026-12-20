"""Thread-safe bounded sliding-window rate limiter with Render-safe client IP extraction."""

from __future__ import annotations

import ipaddress
import math
import threading
import time
from collections import OrderedDict, deque
from dataclasses import dataclass

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.auth import verify_api_key_hash


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    reset_seconds: int


def _validate_ip(candidate: str | None) -> str | None:
    if not candidate:
        return None
    cleaned = candidate.strip()
    if not cleaned:
        return None
    try:
        return str(ipaddress.ip_address(cleaned))
    except ValueError:
        return None


def extract_client_ip(request: Request, trusted_proxy_hops: int = 1) -> str:
    """Extract client IP safely for Render's Cloudflare + reverse-proxy chain.

    Order of trust:
    1. True-Client-IP (populated by Render's Cloudflare edge; validated IP)
    2. CF-Connecting-IP (validated IP)
    3. X-Forwarded-For parsed from the RIGHT at index `-trusted_proxy_hops`
       (never the spoofable left-most element!)
    4. Direct socket client host
    """
    for header_name in ("true-client-ip", "cf-connecting-ip"):
        valid = _validate_ip(request.headers.get(header_name))
        if valid is not None:
            return valid

    xff = request.headers.get("x-forwarded-for")
    if xff:
        raw_ips = [part.strip() for part in xff.split(",") if part.strip()]
        if raw_ips:
            hop = max(1, trusted_proxy_hops)
            idx = max(0, len(raw_ips) - hop)
            # Right-most trusted hop; never trust an attacker-prepended left-most value.
            candidate = raw_ips[idx]
            valid = _validate_ip(candidate)
            if valid is not None:
                return valid

    return request.client.host if request.client else "unknown"


class SlidingWindowRateLimiter:
    """Bounded, thread-safe in-memory per-bucket sliding window counter."""

    def __init__(self, limit: int, window_seconds: int, max_buckets: int = 10_000) -> None:
        self.limit = max(1, limit)
        self.window_seconds = max(1, window_seconds)
        self.max_buckets = max(1, max_buckets)
        self._buckets: OrderedDict[str, deque[float]] = OrderedDict()
        self._lock = threading.Lock()

    def _prune_expired(self, cutoff: float) -> None:
        expired_keys: list[str] = []
        for key, dq in self._buckets.items():
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if not dq:
                expired_keys.append(key)
        for key in expired_keys:
            del self._buckets[key]

    def check(self, bucket: str, now: float | None = None) -> RateLimitResult:
        current = time.monotonic() if now is None else now
        cutoff = current - self.window_seconds

        with self._lock:
            dq = self._buckets.get(bucket)
            if dq is None:
                if len(self._buckets) >= self.max_buckets:
                    self._prune_expired(cutoff)
                while len(self._buckets) >= self.max_buckets:
                    self._buckets.popitem(last=False)
                dq = deque()
                self._buckets[bucket] = dq
            else:
                self._buckets.move_to_end(bucket)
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

    def bucket_count(self) -> int:
        with self._lock:
            return len(self._buckets)


def _rate_limit_response(result: RateLimitResult, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"detail": detail},
        headers={
            "Retry-After": str(result.reset_seconds),
            "X-RateLimit-Limit": str(result.limit),
            "X-RateLimit-Remaining": "0",
            "X-RateLimit-Reset": str(result.reset_seconds),
        },
    )


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Apply sliding-window rate limits keyed on verified key_id or client IP, plus failed-auth throttling."""

    async def dispatch(self, request: Request, call_next) -> Response:
        settings = request.app.state.settings
        limiter: SlidingWindowRateLimiter = request.app.state.rate_limiter
        auth_fail_limiter: SlidingWindowRateLimiter = request.app.state.auth_fail_limiter

        client_ip = extract_client_ip(request, trusted_proxy_hops=settings.trusted_proxy_hops)
        raw_key = request.headers.get("x-api-key")
        verified_key_id = verify_api_key_hash(raw_key, settings.api_key_hashes)

        if verified_key_id is not None:
            request.state.key_id = verified_key_id
            bucket = f"key:{verified_key_id}"
        else:
            bucket = f"ip:{client_ip}"

        # Enforce dedicated failed-auth throttle before routing protected paths with missing/bad keys
        if request.url.path.startswith("/v1/") and verified_key_id is None:
            fail_res = auth_fail_limiter.check(f"authfail:{client_ip}")
            if not fail_res.allowed:
                return _rate_limit_response(fail_res, "Too many failed authentication attempts. Retry later.")

        result = limiter.check(bucket)
        if not result.allowed:
            return _rate_limit_response(result, "Rate limit exceeded. Retry later.")

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(result.limit)
        response.headers["X-RateLimit-Remaining"] = str(result.remaining)
        response.headers["X-RateLimit-Reset"] = str(result.reset_seconds)
        return response
