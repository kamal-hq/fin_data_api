"""Public /health endpoint returning service status and snapshot metadata."""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.db import fetch_metadata, get_db_connection
from app.schemas import HealthResponse


router = APIRouter(tags=["System"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service health and dataset freshness metadata",
)
def get_health(request: Request) -> HealthResponse:
    settings = request.app.state.settings
    with get_db_connection(settings.db_path) as conn:
        meta = fetch_metadata(conn)

    return HealthResponse(
        status="ok",
        service="fin_data_api",
        version=settings.app_version,
        environment=settings.app_env,
        read_only=True,
        dataset_version=meta.get("dataset_version", "unknown"),
        refreshed_at_utc=meta.get("refreshed_at_utc", "unknown"),
        p2_source_status=meta.get("p2_source_status", "unknown"),
        p1_p5_source_status=meta.get("p1_p5_source_status", "unknown"),
        p2_latest_period=meta.get("p2_latest_period", "unknown"),
        p1_p5_latest_quarter=meta.get("p1_p5_latest_quarter", "unknown"),
        row_counts={
            "companies": int(meta.get("companies_count", 0)),
            "peer_summaries": int(meta.get("peer_summaries_count", 0)),
            "financial_rows": int(meta.get("financial_rows_count", 0)),
            "fund_quarter_rows": int(meta.get("fund_quarter_rows_count", 0)),
            "signals": int(meta.get("signals_count", 0)),
        },
        content_digest=meta.get("content_digest", ""),
    )
