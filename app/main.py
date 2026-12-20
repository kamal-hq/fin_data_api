"""FastAPI application factory and ASGI entrypoint for fin_data_api."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import Settings
from app.logging_utils import StructuredLoggingMiddleware
from app.rate_limit import RateLimitMiddleware, SlidingWindowRateLimiter
from app.routers import financials, funds, health, signals


LOGGER = logging.getLogger("fin_data_api.errors")


def _configure_logging() -> None:
    root = logging.getLogger("fin_data_api")
    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        root.addHandler(handler)
    root.setLevel(logging.INFO)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create configured FastAPI app with CORS, rate limiting, logging, and read-only routes."""
    _configure_logging()
    resolved_settings = settings or Settings.from_env()

    application = FastAPI(
        title="Financial Data API (fin_data_api)",
        description=(
            "Secured, strictly read-only REST API serving reconciled SEC XBRL company financials & "
            "TTM ratios (`synced_live_project2`) plus **sample** 13F institutional fund & convergence "
            "signal contract fixtures (not real holdings). Informational use only — not investment advice. "
            "Compliance docs: `docs/compliance/privacy_policy.md`, `docs/compliance/terms_of_service.md`, "
            "`docs/compliance/licenses_and_attribution.md`."
        ),
        version=resolved_settings.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    application.state.settings = resolved_settings
    application.state.rate_limiter = SlidingWindowRateLimiter(
        limit=resolved_settings.rate_limit_requests,
        window_seconds=resolved_settings.rate_limit_window_seconds,
        max_buckets=resolved_settings.rate_limit_max_buckets,
    )
    application.state.auth_fail_limiter = SlidingWindowRateLimiter(
        limit=resolved_settings.auth_fail_rate_limit_requests,
        window_seconds=resolved_settings.rate_limit_window_seconds,
        max_buckets=resolved_settings.rate_limit_max_buckets,
    )

    @application.exception_handler(FileNotFoundError)
    async def _db_unavailable_handler(request: Request, exc: FileNotFoundError) -> JSONResponse:
        LOGGER.error("Snapshot database unavailable for %s (%s)", request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={"detail": "Service data snapshot temporarily unavailable."},
        )

    @application.exception_handler(Exception)
    async def _unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        LOGGER.error("Unhandled error on %s (%s)", request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error."},
        )

    # Order matters: outermost runs first -> CORS -> StructuredLogging -> RateLimit -> Router
    application.add_middleware(RateLimitMiddleware)
    application.add_middleware(StructuredLoggingMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(resolved_settings.cors_allowed_origins),
        allow_credentials=False,
        allow_methods=["GET"],
        allow_headers=["X-API-Key", "Accept"],
    )

    application.include_router(health.router)
    application.include_router(funds.router)
    application.include_router(signals.router)
    application.include_router(financials.router)
    return application


app = create_app()
