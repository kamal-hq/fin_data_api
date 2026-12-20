"""Structured JSON request logging and security response headers (zero-secret hygiene)."""

from __future__ import annotations

import json
import logging
import time
import uuid
from datetime import datetime, timezone

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.rate_limit import extract_client_ip


LOGGER = logging.getLogger("fin_data_api.access")


def format_access_record(
    *,
    request_id: str,
    method: str,
    path: str,
    status_code: int,
    duration_ms: float,
    client_ip: str,
    key_id: str | None,
) -> str:
    """Serialize an access log line containing metadata only (never raw headers/keys)."""
    payload = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "request_id": request_id,
        "method": method,
        "path": path,
        "status_code": status_code,
        "duration_ms": round(duration_ms, 2),
        "client_ip": client_ip,
        "key_id": key_id or "anonymous",
    }
    return json.dumps(payload, separators=(",", ":"))


class StructuredLoggingMiddleware(BaseHTTPMiddleware):
    """Emit structured JSON logs and attach X-Request-ID + security headers."""

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = uuid.uuid4().hex[:12]
        request.state.request_id = request_id
        start = time.perf_counter()

        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000.0

        settings = request.app.state.settings
        client_ip = extract_client_ip(request, trusted_proxy_hops=settings.trusted_proxy_hops)

        key_id = getattr(request.state, "key_id", None)
        LOGGER.info(
            format_access_record(
                request_id=request_id,
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=duration_ms,
                client_ip=client_ip,
                key_id=key_id,
            )
        )

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        forwarded_proto = request.headers.get("x-forwarded-proto", "").lower()
        if settings.app_env == "production" or forwarded_proto == "https" or request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response
