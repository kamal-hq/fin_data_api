"""Protected /v1/financials/{ticker} endpoint serving Project 2 validated financials."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, status

from app.auth import require_api_key
from app.db import (
    fetch_metadata,
    get_db_connection,
    list_available_tickers,
    query_financials_by_ticker,
)
from app.schemas import FinancialsResponse, PaginationMeta


router = APIRouter(prefix="/v1", tags=["Company Financials"])


@router.get(
    "/financials/{ticker}",
    response_model=FinancialsResponse,
    summary="Get validated quarterly financials & TTM ratios for a ticker",
)
def get_financials(
    request: Request,
    _key_id: str = Depends(require_api_key),
    ticker: str = Path(
        ...,
        pattern=r"^[A-Za-z]{1,5}$",
        description="Stock ticker symbol (e.g. KO, PEP, MDLZ, KDP, MNST).",
    ),
    fiscal_year: int | None = Query(default=None, ge=2000, le=2100),
    fiscal_quarter: int | None = Query(default=None, ge=1, le=4),
    from_period: str | None = Query(
        default=None,
        pattern=r"^\d{4}-Q[1-4]$",
        description="Inclusive lower period bound (e.g. 2024-Q1).",
    ),
    to_period: str | None = Query(
        default=None,
        pattern=r"^\d{4}-Q[1-4]$",
        description="Inclusive upper period bound (e.g. 2026-Q3).",
    ),
    limit: int = Query(default=24, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10000),
) -> FinancialsResponse:
    settings = request.app.state.settings
    with get_db_connection(settings.db_path) as conn:
        meta = fetch_metadata(conn)
        company, peer_summary, total, items = query_financials_by_ticker(
            conn,
            ticker=ticker,
            fiscal_year=fiscal_year,
            fiscal_quarter=fiscal_quarter,
            from_period=from_period,
            to_period=to_period,
            limit=limit,
            offset=offset,
        )
        if company is None:
            available = ", ".join(list_available_tickers(conn))
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Ticker '{ticker.upper()}' not found. Available tickers: {available}.",
            )

    return FinancialsResponse(
        data_source=meta.get("p2_source_status", "synced_live_project2"),
        company=company,
        latest_peer_summary=peer_summary,
        pagination=PaginationMeta(
            total=total,
            limit=limit,
            offset=offset,
            returned=len(items),
            has_more=(offset + len(items)) < total,
        ),
        items=items,
    )
