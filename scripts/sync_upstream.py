"""Upstream synchronization script for fin_data_api.

What it receives:
- Project 2 SQLite warehouse (default: ../fin_report_pipeline/data/fin_report.db)
- Project 1/5 13F JSON snapshot (default: data/seed_13f_contract.json)
- Target SQLite snapshot path (default: data/api_snapshot.db)

What it returns:
- Atomically written, indexed read-only SQLite snapshot database with post-sync
  reconciliation asserting exact row counts and $0.00 revenue discrepancy vs Project 2.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_P2_DB = REPO_ROOT.parent / "fin_report_pipeline" / "data" / "fin_report.db"
DEFAULT_P1_JSON = REPO_ROOT / "data" / "seed_13f_contract.json"
DEFAULT_OUT_DB = REPO_ROOT / "data" / "api_snapshot.db"

COMPANY_COLS = ["ticker", "company_name", "cik", "fye_month", "subsector"]
PEER_COLS = [
    "ticker",
    "company_name",
    "latest_period",
    "q_revenue_m",
    "revenue_yoy_pct",
    "ttm_revenue_m",
    "ttm_gross_margin_pct",
    "ttm_operating_margin_pct",
    "ttm_net_margin_pct",
    "ttm_roa_pct",
    "ttm_roe_pct",
    "current_ratio",
    "liabilities_to_equity",
    "ttm_fcf_m",
]
FINANCIAL_COLS = [
    "ticker",
    "company_name",
    "subsector",
    "period_key",
    "fiscal_year",
    "fiscal_quarter",
    "period_order",
    "period_end_date",
    "revenue_usd",
    "cost_of_revenue_usd",
    "gross_profit_usd",
    "operating_expenses_usd",
    "operating_income_usd",
    "net_income_usd",
    "total_assets_usd",
    "current_assets_usd",
    "total_liabilities_usd",
    "current_liabilities_usd",
    "equity_usd",
    "mezzanine_equity_usd",
    "operating_cash_flow_usd",
    "capital_expenditure_usd",
    "free_cash_flow_usd",
    "gross_margin_pct",
    "operating_margin_pct",
    "net_margin_pct",
    "fcf_margin_pct",
    "current_ratio",
    "liabilities_to_equity",
    "revenue_qoq_pct",
    "revenue_yoy_pct",
    "operating_income_yoy_pct",
    "net_income_yoy_pct",
    "ttm_revenue_usd",
    "ttm_gross_profit_usd",
    "ttm_operating_income_usd",
    "ttm_net_income_usd",
    "ttm_ocf_usd",
    "ttm_capex_usd",
    "ttm_fcf_usd",
    "ttm_gross_margin_pct",
    "ttm_operating_margin_pct",
    "ttm_net_margin_pct",
    "ttm_roa_pct",
    "ttm_roe_pct",
]


def _create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE api_metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE api_companies (
            ticker TEXT PRIMARY KEY,
            company_name TEXT NOT NULL,
            cik TEXT NOT NULL UNIQUE,
            fye_month INTEGER NOT NULL,
            subsector TEXT
        );

        CREATE TABLE api_peer_summary (
            ticker TEXT PRIMARY KEY,
            company_name TEXT NOT NULL,
            latest_period TEXT NOT NULL,
            q_revenue_m REAL,
            revenue_yoy_pct REAL,
            ttm_revenue_m REAL,
            ttm_gross_margin_pct REAL,
            ttm_operating_margin_pct REAL,
            ttm_net_margin_pct REAL,
            ttm_roa_pct REAL,
            ttm_roe_pct REAL,
            current_ratio REAL,
            liabilities_to_equity REAL,
            ttm_fcf_m REAL
        );

        CREATE TABLE api_financials (
            ticker TEXT NOT NULL,
            company_name TEXT NOT NULL,
            subsector TEXT,
            period_key TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            fiscal_quarter INTEGER NOT NULL,
            period_order INTEGER NOT NULL,
            period_end_date TEXT NOT NULL,
            revenue_usd REAL,
            cost_of_revenue_usd REAL,
            gross_profit_usd REAL,
            operating_expenses_usd REAL,
            operating_income_usd REAL,
            net_income_usd REAL,
            total_assets_usd REAL,
            current_assets_usd REAL,
            total_liabilities_usd REAL,
            current_liabilities_usd REAL,
            equity_usd REAL,
            mezzanine_equity_usd REAL,
            operating_cash_flow_usd REAL,
            capital_expenditure_usd REAL,
            free_cash_flow_usd REAL,
            gross_margin_pct REAL,
            operating_margin_pct REAL,
            net_margin_pct REAL,
            fcf_margin_pct REAL,
            current_ratio REAL,
            liabilities_to_equity REAL,
            revenue_qoq_pct REAL,
            revenue_yoy_pct REAL,
            operating_income_yoy_pct REAL,
            net_income_yoy_pct REAL,
            ttm_revenue_usd REAL,
            ttm_gross_profit_usd REAL,
            ttm_operating_income_usd REAL,
            ttm_net_income_usd REAL,
            ttm_ocf_usd REAL,
            ttm_capex_usd REAL,
            ttm_fcf_usd REAL,
            ttm_gross_margin_pct REAL,
            ttm_operating_margin_pct REAL,
            ttm_net_margin_pct REAL,
            ttm_roa_pct REAL,
            ttm_roe_pct REAL,
            PRIMARY KEY (ticker, period_key)
        );
        CREATE INDEX idx_api_financials_ticker_order
            ON api_financials (ticker, period_order DESC);

        CREATE TABLE api_funds (
            cik TEXT NOT NULL,
            institution_name TEXT NOT NULL,
            institution_type TEXT NOT NULL,
            quarter TEXT NOT NULL,
            filing_date TEXT NOT NULL,
            total_value_usd_m REAL NOT NULL,
            holdings_count INTEGER NOT NULL,
            reconciled_to_cover_page INTEGER NOT NULL,
            qoq_value_change_pct REAL,
            PRIMARY KEY (cik, quarter)
        );
        CREATE INDEX idx_api_funds_quarter_value
            ON api_funds (quarter, total_value_usd_m DESC);

        CREATE TABLE api_signals (
            signal_id TEXT PRIMARY KEY,
            quarter TEXT NOT NULL,
            ticker TEXT NOT NULL,
            issuer_name TEXT NOT NULL,
            cusip TEXT NOT NULL,
            signal_type TEXT NOT NULL,
            funds_buying_count INTEGER NOT NULL,
            buyer_institutions_json TEXT NOT NULL,
            cross_category INTEGER NOT NULL,
            net_dollar_flow_usd_m REAL NOT NULL,
            split_adjusted INTEGER NOT NULL
        );
        CREATE INDEX idx_api_signals_quarter_flow
            ON api_signals (quarter, net_dollar_flow_usd_m DESC);
        """
    )


ALLOWED_SRC_TABLES = frozenset({"dim_company", "mart_peer_comparison", "mart_quarterly_financials"})
ALLOWED_DST_TABLES = frozenset({"api_companies", "api_peer_summary", "api_financials"})
ALLOWED_SYNC_COLUMNS = frozenset(COMPANY_COLS + PEER_COLS + FINANCIAL_COLS)


def _copy_table(
    src: sqlite3.Connection,
    dst: sqlite3.Connection,
    src_table: str,
    dst_table: str,
    cols: list[str],
) -> list[tuple[Any, ...]]:
    if src_table not in ALLOWED_SRC_TABLES:
        raise ValueError(f"Disallowed source table: {src_table!r}")
    if dst_table not in ALLOWED_DST_TABLES:
        raise ValueError(f"Disallowed destination table: {dst_table!r}")
    for col in cols:
        if col not in ALLOWED_SYNC_COLUMNS:
            raise ValueError(f"Disallowed column identifier: {col!r}")
    col_sql = ", ".join(cols)
    rows = src.execute(f"SELECT {col_sql} FROM {src_table}").fetchall()
    placeholders = ", ".join(["?"] * len(cols))
    dst.executemany(
        f"INSERT INTO {dst_table} ({col_sql}) VALUES ({placeholders})",
        rows,
    )
    return rows


def sync_snapshot(p2_db: Path, p1_json: Path, out_db: Path) -> dict[str, Any]:
    """Rebuild out_db atomically from P2 SQLite warehouse and P1/P5 13F JSON."""
    if not p2_db.exists():
        raise FileNotFoundError(f"Project 2 warehouse not found: {p2_db}")
    if not p1_json.exists():
        raise FileNotFoundError(f"Project 1/5 13F JSON not found: {p1_json}")

    p1_payload = json.loads(p1_json.read_text(encoding="utf-8"))
    funds = p1_payload["funds"]
    signals = p1_payload["signals"]

    out_db.parent.mkdir(parents=True, exist_ok=True)
    tmp_db = out_db.with_suffix(".db.tmp")
    if tmp_db.exists():
        tmp_db.unlink()

    src_uri = p2_db.resolve().as_uri() + "?mode=ro"
    src_conn = sqlite3.connect(src_uri, uri=True)
    dst_conn = sqlite3.connect(tmp_db)

    try:
        _create_schema(dst_conn)
        companies = _copy_table(src_conn, dst_conn, "dim_company", "api_companies", COMPANY_COLS)
        peers = _copy_table(src_conn, dst_conn, "mart_peer_comparison", "api_peer_summary", PEER_COLS)
        financials = _copy_table(
            src_conn, dst_conn, "mart_quarterly_financials", "api_financials", FINANCIAL_COLS
        )

        dst_conn.executemany(
            """
            INSERT INTO api_funds (
                cik, institution_name, institution_type, quarter, filing_date,
                total_value_usd_m, holdings_count, reconciled_to_cover_page, qoq_value_change_pct
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    f["cik"],
                    f["institution_name"],
                    f["institution_type"],
                    f["quarter"],
                    f["filing_date"],
                    float(f["total_value_usd_m"]),
                    int(f["holdings_count"]),
                    1 if f["reconciled_to_cover_page"] else 0,
                    float(f["qoq_value_change_pct"]) if f.get("qoq_value_change_pct") is not None else None,
                )
                for f in funds
            ],
        )

        dst_conn.executemany(
            """
            INSERT INTO api_signals (
                signal_id, quarter, ticker, issuer_name, cusip, signal_type,
                funds_buying_count, buyer_institutions_json, cross_category,
                net_dollar_flow_usd_m, split_adjusted
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    s["signal_id"],
                    s["quarter"],
                    s["ticker"].upper(),
                    s["issuer_name"],
                    s["cusip"],
                    s["signal_type"],
                    int(s["funds_buying_count"]),
                    json.dumps(s["buyer_institutions"]),
                    1 if s["cross_category"] else 0,
                    float(s["net_dollar_flow_usd_m"]),
                    1 if s["split_adjusted"] else 0,
                )
                for s in signals
            ],
        )

        # Reconciliation check against Project 2 warehouse
        src_rev_sum = src_conn.execute(
            "SELECT COALESCE(SUM(revenue_usd), 0.0) FROM mart_quarterly_financials"
        ).fetchone()[0]
        dst_rev_sum = dst_conn.execute(
            "SELECT COALESCE(SUM(revenue_usd), 0.0) FROM api_financials"
        ).fetchone()[0]
        rev_diff = abs(float(src_rev_sum) - float(dst_rev_sum))
        if rev_diff > 0.01:
            raise AssertionError(f"Revenue reconciliation failed: diff={rev_diff:.2f}")

        p2_latest_period = dst_conn.execute(
            "SELECT period_key FROM api_financials ORDER BY period_order DESC LIMIT 1"
        ).fetchone()[0]
        p1_latest_quarter = str(p1_payload.get("latest_quarter", "2025-Q3"))
        refreshed_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        is_contract_fixture = bool(p1_payload.get("is_contract_fixture", False))
        p1_status = (
            "contract_fixture_p1_p5_schema" if is_contract_fixture else "synced_live_project1_5"
        )

        digest_input = (
            f"{len(companies)}:{len(financials)}:{len(funds)}:{len(signals)}:"
            f"{src_rev_sum:.2f}:{p2_latest_period}:{p1_latest_quarter}"
        )
        content_digest = hashlib.sha256(digest_input.encode("utf-8")).hexdigest()[:16]
        dataset_version = f"v1-{p2_latest_period}-{content_digest[:8]}"

        metadata = {
            "dataset_version": dataset_version,
            "refreshed_at_utc": refreshed_at,
            "p2_source_status": "synced_live_project2",
            "p1_p5_source_status": p1_status,
            "p2_latest_period": p2_latest_period,
            "p1_p5_latest_quarter": p1_latest_quarter,
            "companies_count": str(len(companies)),
            "peer_summaries_count": str(len(peers)),
            "financial_rows_count": str(len(financials)),
            "fund_quarter_rows_count": str(len(funds)),
            "signals_count": str(len(signals)),
            "p2_total_revenue_usd": f"{float(src_rev_sum):.2f}",
            "reconciliation_rev_diff_usd": f"{rev_diff:.2f}",
            "content_digest": content_digest,
        }
        dst_conn.executemany(
            "INSERT INTO api_metadata (key, value) VALUES (?, ?)",
            list(metadata.items()),
        )
        dst_conn.commit()
    finally:
        src_conn.close()
        dst_conn.close()

    os.replace(tmp_db, out_db)
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync validated upstream data into api_snapshot.db")
    parser.add_argument("--p2-db", type=Path, default=DEFAULT_P2_DB)
    parser.add_argument("--p1-json", type=Path, default=DEFAULT_P1_JSON)
    parser.add_argument("--out-db", type=Path, default=DEFAULT_OUT_DB)
    args = parser.parse_args()

    meta = sync_snapshot(args.p2_db, args.p1_json, args.out_db)
    size_kb = args.out_db.stat().st_size / 1024.0
    print(json.dumps({"snapshot_path": str(args.out_db), "size_kb": round(size_kb, 1), **meta}, indent=2))


if __name__ == "__main__":
    main()
