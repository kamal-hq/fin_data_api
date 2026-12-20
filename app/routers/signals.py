"""Protected /v1/signals endpoint serving Smart Money Convergence signals."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, Request

from app.auth import require_api_key
from app.db import fetch_metadata, get_db_connection, query_signals
from app.schemas import PaginationMeta, SignalsResponse


router = APIRouter(prefix="/v1", tags=["Convergence Signals"])


@router.get(
    "/signals",
    response_model=SignalsResponse,
    summary="List Smart Money Convergence institutional signals",
)
def list_signals(
    request: Request,
    _key_id: str = Depends(require_api_key),
    quarter: str | None = Query(
        default=None,
        pattern=r"^\d{4}-Q[1-4]$",
        description="Filter by filing quarter (e.g. 2025-Q3).",
    ),
    ticker: str | None = Query(
        default=None,
        pattern=r"^[A-Za-z]{1,6}$",
        description="Filter by equity ticker symbol (e.g. GOOGL).",
    ),
    signal_type: Literal[
        "cross_category_convergence",
        "hedge_fund_only_convergence",
        "new_position_cluster",
    ]
    | None = Query(default=None),
    min_funds_buying: int | None = Query(default=None, ge=1, le=20),
    cross_category_only: bool = Query(
        default=False,
        description="When true, return only multi-institution-type convergence signals.",
    ),
    sort_by: Literal["net_dollar_flow_usd_m", "funds_buying_count", "ticker"] = Query(
        default="net_dollar_flow_usd_m"
    ),
    sort_dir: Literal["desc", "asc"] = Query(default="desc"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10000),
) -> SignalsResponse:
    settings = request.app.state.settings
    with get_db_connection(settings.db_path) as conn:
        meta = fetch_metadata(conn)
        total, items = query_signals(
            conn,
            quarter=quarter,
            ticker=ticker,
            signal_type=signal_type,
            min_funds_buying=min_funds_buying,
            cross_category_only=cross_category_only,
            sort_by=sort_by,
            sort_dir=sort_dir,
            limit=limit,
            offset=offset,
        )

    source_status = meta.get("p1_p5_source_status", "contract_fixture_p1_p5_schema")
    return SignalsResponse(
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
