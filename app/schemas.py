"""Strict Pydantic v2 response models for fin_data_api."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    detail: str


class PaginationMeta(BaseModel):
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)
    returned: int = Field(ge=0)
    has_more: bool


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    environment: str
    read_only: bool
    dataset_version: str
    refreshed_at_utc: str
    p2_source_status: str
    p1_p5_source_status: str
    p2_latest_period: str
    p1_p5_latest_quarter: str
    row_counts: dict[str, int]
    content_digest: str


class FundItem(BaseModel):
    cik: str
    institution_name: str
    institution_type: str
    quarter: str
    filing_date: str
    total_value_usd_m: float
    holdings_count: int
    reconciled_to_cover_page: bool
    qoq_value_change_pct: float | None = None


class FundsResponse(BaseModel):
    data_source: str
    is_contract_fixture: bool
    pagination: PaginationMeta
    items: list[FundItem]


class SignalItem(BaseModel):
    signal_id: str
    quarter: str
    ticker: str
    issuer_name: str
    cusip: str
    signal_type: str
    funds_buying_count: int
    buyer_institutions: list[str]
    cross_category: bool
    net_dollar_flow_usd_m: float
    split_adjusted: bool


class SignalsResponse(BaseModel):
    data_source: str
    is_contract_fixture: bool
    pagination: PaginationMeta
    items: list[SignalItem]


class CompanyInfo(BaseModel):
    ticker: str
    company_name: str
    cik: str
    fye_month: int
    subsector: str | None = None


class PeerSummary(BaseModel):
    ticker: str
    company_name: str
    latest_period: str
    q_revenue_m: float | None = None
    revenue_yoy_pct: float | None = None
    ttm_revenue_m: float | None = None
    ttm_gross_margin_pct: float | None = None
    ttm_operating_margin_pct: float | None = None
    ttm_net_margin_pct: float | None = None
    ttm_roa_pct: float | None = None
    ttm_roe_pct: float | None = None
    current_ratio: float | None = None
    liabilities_to_equity: float | None = None
    ttm_fcf_m: float | None = None


class QuarterlyFinancialItem(BaseModel):
    ticker: str
    company_name: str
    subsector: str | None = None
    period_key: str
    fiscal_year: int
    fiscal_quarter: int
    period_order: int
    period_end_date: str
    revenue_usd: float | None = None
    cost_of_revenue_usd: float | None = None
    gross_profit_usd: float | None = None
    operating_expenses_usd: float | None = None
    operating_income_usd: float | None = None
    net_income_usd: float | None = None
    total_assets_usd: float | None = None
    current_assets_usd: float | None = None
    total_liabilities_usd: float | None = None
    current_liabilities_usd: float | None = None
    equity_usd: float | None = None
    mezzanine_equity_usd: float | None = None
    operating_cash_flow_usd: float | None = None
    capital_expenditure_usd: float | None = None
    free_cash_flow_usd: float | None = None
    gross_margin_pct: float | None = None
    operating_margin_pct: float | None = None
    net_margin_pct: float | None = None
    fcf_margin_pct: float | None = None
    current_ratio: float | None = None
    liabilities_to_equity: float | None = None
    revenue_qoq_pct: float | None = None
    revenue_yoy_pct: float | None = None
    operating_income_yoy_pct: float | None = None
    net_income_yoy_pct: float | None = None
    ttm_revenue_usd: float | None = None
    ttm_gross_profit_usd: float | None = None
    ttm_operating_income_usd: float | None = None
    ttm_net_income_usd: float | None = None
    ttm_ocf_usd: float | None = None
    ttm_capex_usd: float | None = None
    ttm_fcf_usd: float | None = None
    ttm_gross_margin_pct: float | None = None
    ttm_operating_margin_pct: float | None = None
    ttm_net_margin_pct: float | None = None
    ttm_roa_pct: float | None = None
    ttm_roe_pct: float | None = None


class FinancialsResponse(BaseModel):
    data_source: str
    company: CompanyInfo
    latest_peer_summary: PeerSummary | None = None
    pagination: PaginationMeta
    items: list[QuarterlyFinancialItem]
