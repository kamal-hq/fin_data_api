"""FastAPI application factory and ASGI entrypoint for fin_data_api."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings
from app.logging_utils import StructuredLoggingMiddleware
from app.rate_limit import RateLimitMiddleware, SlidingWindowRateLimiter
from app.routers import financials, funds, health, signals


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
            "Secured, strictly read-only REST API serving reconciled institutional 13F fund "
            "summaries, Smart Money Convergence signals, and SEC XBRL company financials & TTM ratios."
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
