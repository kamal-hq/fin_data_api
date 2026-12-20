"""Protected /v1/funds endpoint serving institutional 13F fund summaries."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, Request

from app.auth import require_api_key
from app.db import fetch_metadata, get_db_connection, query_funds
from app.schemas import FundsResponse, PaginationMeta


router = APIRouter(prefix="/v1", tags=["13F Institutional Funds"])


@router.get(
    "/funds",
    response_model=FundsResponse,
    summary="List institutional 13F fund summaries",
)
def list_funds(
    request: Request,
    _key_id: str = Depends(require_api_key),
    quarter: str | None = Query(
        default=None,
        pattern=r"^\d{4}-Q[1-4]$",
        description="Filter by filing quarter (e.g. 2025-Q3).",
    ),
    institution_type: Literal["conglomerate", "sovereign_wealth", "hedge_fund"] | None = Query(
        default=None,
        description="Filter by institutional investor classification.",
    ),
    min_aum_usd_m: float | None = Query(
        default=None,
        ge=0.0,
        description="Minimum reported 13F value in USD millions.",
    ),
    search: str | None = Query(
        default=None,
        min_length=1,
        max_length=80,
        description="Case-insensitive substring match on institution_name.",
    ),
    sort_by: Literal[
        "total_value_usd_m",
        "institution_name",
        "holdings_count",
        "qoq_value_change_pct",
    ] = Query(default="total_value_usd_m"),
    sort_dir: Literal["desc", "asc"] = Query(default="desc"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10000),
) -> FundsResponse:
    settings = request.app.state.settings
    with get_db_connection(settings.db_path) as conn:
        meta = fetch_metadata(conn)
        total, items = query_funds(
            conn,
            quarter=quarter,
            institution_type=institution_type,
            min_aum_usd_m=min_aum_usd_m,
            search=search,
            sort_by=sort_by,
            sort_dir=sort_dir,
            limit=limit,
            offset=offset,
        )

    source_status = meta.get("p1_p5_source_status", "contract_fixture_p1_p5_schema")
    return FundsResponse(
        data_source=source_status,
        is_contract_fixture=source_status != "synced_live_project1_5",
        pagination=PaginationMeta(
            total=total,
            limit=limit,
            offset=offset,
            returned=len(items),
            has_more=(offset + len(items)) < total,
        ),
        items=items,
    )
