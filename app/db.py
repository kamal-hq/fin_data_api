"""Read-only SQLite data access layer for fin_data_api."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator


FUND_SORT_COLUMNS = {
    "total_value_usd_m": "total_value_usd_m",
    "institution_name": "institution_name",
    "holdings_count": "holdings_count",
    "qoq_value_change_pct": "qoq_value_change_pct",
}

SIGNAL_SORT_COLUMNS = {
    "net_dollar_flow_usd_m": "net_dollar_flow_usd_m",
    "funds_buying_count": "funds_buying_count",
    "ticker": "ticker",
}

SORT_DIRECTIONS = {"asc": "ASC", "desc": "DESC"}


def open_readonly_connection(db_path: Path) -> sqlite3.Connection:
    """Open the snapshot SQLite database strictly in read-only URI mode."""
    resolved = Path(db_path).resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"Snapshot database not found: {resolved}")
    uri = resolved.as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_db_connection(db_path: Path) -> Iterator[sqlite3.Connection]:
    conn = open_readonly_connection(db_path)
    try:
        yield conn
    finally:
        conn.close()


def fetch_metadata(conn: sqlite3.Connection) -> dict[str, str]:
    rows = conn.execute("SELECT key, value FROM api_metadata").fetchall()
    return {row["key"]: row["value"] for row in rows}


def query_funds(
    conn: sqlite3.Connection,
    *,
    quarter: str | None = None,
    institution_type: str | None = None,
    min_aum_usd_m: float | None = None,
    search: str | None = None,
    sort_by: str = "total_value_usd_m",
    sort_dir: str = "desc",
    limit: int = 20,
    offset: int = 0,
) -> tuple[int, list[dict[str, Any]]]:
    clauses: list[str] = []
    params: list[Any] = []

    if quarter:
        clauses.append("quarter = ?")
        params.append(quarter)
    if institution_type:
        clauses.append("institution_type = ?")
        params.append(institution_type)
    if min_aum_usd_m is not None:
        clauses.append("total_value_usd_m >= ?")
        params.append(min_aum_usd_m)
    if search:
        clauses.append("LOWER(institution_name) LIKE ?")
        params.append(f"%{search.strip().lower()}%")

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sort_col = FUND_SORT_COLUMNS[sort_by]
    sort_order = SORT_DIRECTIONS[sort_dir]

    total = conn.execute(
        f"SELECT COUNT(*) FROM api_funds {where_sql}",
        params,
    ).fetchone()[0]

    rows = conn.execute(
        f"""
        SELECT cik, institution_name, institution_type, quarter, filing_date,
               total_value_usd_m, holdings_count, reconciled_to_cover_page, qoq_value_change_pct
        FROM api_funds
        {where_sql}
        ORDER BY {sort_col} {sort_order}, institution_name ASC
        LIMIT ? OFFSET ?
        """,
        [*params, limit, offset],
    ).fetchall()

    items = [
        {
            "cik": r["cik"],
            "institution_name": r["institution_name"],
            "institution_type": r["institution_type"],
            "quarter": r["quarter"],
            "filing_date": r["filing_date"],
            "total_value_usd_m": r["total_value_usd_m"],
            "holdings_count": r["holdings_count"],
            "reconciled_to_cover_page": bool(r["reconciled_to_cover_page"]),
            "qoq_value_change_pct": r["qoq_value_change_pct"],
        }
        for r in rows
    ]
    return int(total), items


def query_signals(
    conn: sqlite3.Connection,
    *,
    quarter: str | None = None,
    ticker: str | None = None,
    signal_type: str | None = None,
    min_funds_buying: int | None = None,
    cross_category_only: bool = False,
    sort_by: str = "net_dollar_flow_usd_m",
    sort_dir: str = "desc",
    limit: int = 20,
    offset: int = 0,
) -> tuple[int, list[dict[str, Any]]]:
    clauses: list[str] = []
    params: list[Any] = []

    if quarter:
        clauses.append("quarter = ?")
        params.append(quarter)
    if ticker:
        clauses.append("ticker = ?")
        params.append(ticker.strip().upper())
    if signal_type:
        clauses.append("signal_type = ?")
        params.append(signal_type)
    if min_funds_buying is not None:
        clauses.append("funds_buying_count >= ?")
        params.append(min_funds_buying)
    if cross_category_only:
        clauses.append("cross_category = 1")

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sort_col = SIGNAL_SORT_COLUMNS[sort_by]
    sort_order = SORT_DIRECTIONS[sort_dir]

    total = conn.execute(
        f"SELECT COUNT(*) FROM api_signals {where_sql}",
        params,
    ).fetchone()[0]

    rows = conn.execute(
        f"""
        SELECT signal_id, quarter, ticker, issuer_name, cusip, signal_type,
               funds_buying_count, buyer_institutions_json, cross_category,
               net_dollar_flow_usd_m, split_adjusted
        FROM api_signals
        {where_sql}
        ORDER BY {sort_col} {sort_order}, ticker ASC
        LIMIT ? OFFSET ?
        """,
        [*params, limit, offset],
    ).fetchall()

    items = [
        {
            "signal_id": r["signal_id"],
            "quarter": r["quarter"],
            "ticker": r["ticker"],
            "issuer_name": r["issuer_name"],
            "cusip": r["cusip"],
            "signal_type": r["signal_type"],
            "funds_buying_count": r["funds_buying_count"],
            "buyer_institutions": json.loads(r["buyer_institutions_json"]),
            "cross_category": bool(r["cross_category"]),
            "net_dollar_flow_usd_m": r["net_dollar_flow_usd_m"],
            "split_adjusted": bool(r["split_adjusted"]),
        }
        for r in rows
    ]
    return int(total), items


def list_available_tickers(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute("SELECT ticker FROM api_companies ORDER BY ticker ASC").fetchall()
    return [row["ticker"] for row in rows]


def query_financials_by_ticker(
    conn: sqlite3.Connection,
    *,
    ticker: str,
    fiscal_year: int | None = None,
    fiscal_quarter: int | None = None,
    from_period: str | None = None,
    to_period: str | None = None,
    limit: int = 24,
    offset: int = 0,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, int, list[dict[str, Any]]]:
    normalized_ticker = ticker.strip().upper()
    company_row = conn.execute(
        "SELECT ticker, company_name, cik, fye_month, subsector FROM api_companies WHERE ticker = ?",
        (normalized_ticker,),
    ).fetchone()
    if company_row is None:
        return None, None, 0, []

    peer_row = conn.execute(
        "SELECT * FROM api_peer_summary WHERE ticker = ?",
        (normalized_ticker,),
    ).fetchone()

    clauses = ["ticker = ?"]
    params: list[Any] = [normalized_ticker]

    if fiscal_year is not None:
        clauses.append("fiscal_year = ?")
        params.append(fiscal_year)
    if fiscal_quarter is not None:
        clauses.append("fiscal_quarter = ?")
        params.append(fiscal_quarter)
    if from_period:
        clauses.append("period_key >= ?")
        params.append(from_period)
    if to_period:
        clauses.append("period_key <= ?")
        params.append(to_period)

    where_sql = f"WHERE {' AND '.join(clauses)}"
    total = conn.execute(
        f"SELECT COUNT(*) FROM api_financials {where_sql}",
        params,
    ).fetchone()[0]

    rows = conn.execute(
        f"""
        SELECT *
        FROM api_financials
        {where_sql}
        ORDER BY period_order DESC
        LIMIT ? OFFSET ?
        """,
        [*params, limit, offset],
    ).fetchall()

    return (
        dict(company_row),
        dict(peer_row) if peer_row else None,
        int(total),
        [dict(r) for r in rows],
    )
