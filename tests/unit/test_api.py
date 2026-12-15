"""Unit and integration tests for endpoints, auth, validation, rate limits, and DB read-only mode."""

from __future__ import annotations

from pathlib import Path
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import open_readonly_connection
from app.main import create_app
from tests.conftest import REPO_ROOT, SNAPSHOT_DB_PATH


def test_health_endpoint_is_public_and_populated(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["read_only"] is True
    assert body["p2_source_status"] == "synced_live_project2"
    assert body["row_counts"]["companies"] == 5
    assert body["row_counts"]["financial_rows"] == 115
    assert body["row_counts"]["fund_quarter_rows"] == 14
    assert body["row_counts"]["signals"] == 12


@pytest.mark.parametrize("path", ["/v1/funds", "/v1/signals", "/v1/financials/KO"])
def test_missing_api_key_returns_401(client: TestClient, path: str) -> None:
    resp = client.get(path)
    assert resp.status_code == 401


@pytest.mark.parametrize("path", ["/v1/funds", "/v1/signals", "/v1/financials/KO"])
def test_invalid_api_key_returns_403(client: TestClient, path: str) -> None:
    resp = client.get(path, headers={"X-API-Key": "definitely-wrong-key"})
    assert resp.status_code == 403


def test_fail_closed_when_no_api_key_hashes_configured() -> None:
    app = create_app(
        Settings(
            db_path=SNAPSHOT_DB_PATH,
            api_key_hashes=frozenset(),
            app_env="test-fail-closed",
        )
    )
    with TestClient(app) as test_client:
        resp = test_client.get("/v1/funds", headers={"X-API-Key": "any-key"})
        assert resp.status_code == 403


def test_funds_filtering_sorting_and_pagination(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    resp = client.get(
        "/v1/funds",
        params={"quarter": "2025-Q3", "institution_type": "hedge_fund", "limit": 2, "offset": 0},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["is_contract_fixture"] is True
    assert body["pagination"]["total"] == 5
    assert body["pagination"]["returned"] == 2
    assert body["pagination"]["has_more"] is True
    assert all(item["institution_type"] == "hedge_fund" for item in body["items"])

    search_resp = client.get(
        "/v1/funds",
        params={"quarter": "2025-Q3", "search": "temasek", "min_aum_usd_m": 40000},
        headers=auth_headers,
    )
    assert search_resp.status_code == 200
    assert search_resp.json()["pagination"]["total"] == 1
    assert search_resp.json()["items"][0]["cik"] == "0001021944"


def test_signals_filtering(client: TestClient, auth_headers: dict[str, str]) -> None:
    resp = client.get(
        "/v1/signals",
        params={"quarter": "2025-Q3", "cross_category_only": "true", "min_funds_buying": 4},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["pagination"]["total"] == 2
    assert body["items"][0]["ticker"] == "GOOGL"
    assert body["items"][0]["cross_category"] is True
    assert body["items"][0]["split_adjusted"] is True


def test_financials_reconciles_to_snapshot_and_optional_p2_db(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    resp = client.get(
        "/v1/financials/kdp",
        params={"fiscal_year": 2026, "fiscal_quarter": 3, "limit": 5},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["company"]["ticker"] == "KDP"
    assert body["pagination"]["total"] == 1
    item = body["items"][0]
    assert item["period_key"] == "2026-Q3"

    # Reconcile directly against bundled snapshot DB
    with open_readonly_connection(SNAPSHOT_DB_PATH) as conn:
        row = conn.execute(
            "SELECT revenue_usd, mezzanine_equity_usd FROM api_financials WHERE ticker = 'KDP' AND period_key = '2026-Q3'"
        ).fetchone()
    assert item["revenue_usd"] == pytest.approx(row["revenue_usd"], abs=0.01)
    assert item["mezzanine_equity_usd"] == pytest.approx(row["mezzanine_equity_usd"], abs=0.01)

    # Optional cross-check against Project 2 local DB when running locally (skipped cleanly in CI)
    p2_db = REPO_ROOT.parent / "fin_report_pipeline" / "data" / "fin_report.db"
    if p2_db.exists():
        with open_readonly_connection(p2_db) as p2_conn:
            p2_row = p2_conn.execute(
                "SELECT revenue_usd, net_income_usd FROM mart_quarterly_financials WHERE ticker = 'KDP' AND period_key = '2026-Q3'"
            ).fetchone()
        assert item["revenue_usd"] == pytest.approx(p2_row["revenue_usd"], abs=0.01)
        assert item["net_income_usd"] == pytest.approx(p2_row["net_income_usd"], abs=0.01)


def test_validation_404_422_and_read_only_405(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    not_found = client.get("/v1/financials/ZZZZ", headers=auth_headers)
    assert not_found.status_code == 404
    assert "Available tickers" in not_found.json()["detail"]

    bad_ticker = client.get("/v1/financials/KO123", headers=auth_headers)
    assert bad_ticker.status_code == 422

    bad_limit = client.get("/v1/funds", params={"limit": 500}, headers=auth_headers)
    assert bad_limit.status_code == 422

    method_not_allowed = client.post("/v1/funds", headers=auth_headers, json={})
    assert method_not_allowed.status_code == 405


def test_rate_limiter_enforces_429_and_headers(tight_rate_client: TestClient) -> None:
    headers = {"X-API-Key": "test-only-api-key-not-for-prod"}
    for expected_remaining in (2, 1, 0):
        resp = tight_rate_client.get("/v1/funds", headers=headers)
        assert resp.status_code == 200
        assert resp.headers["X-RateLimit-Limit"] == "3"
        assert resp.headers["X-RateLimit-Remaining"] == str(expected_remaining)

    blocked = tight_rate_client.get("/v1/funds", headers=headers)
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) >= 1
    assert blocked.headers["X-RateLimit-Remaining"] == "0"


def test_cors_allows_configured_origin_and_blocks_unknown(client: TestClient) -> None:
    allowed = client.get("/health", headers={"Origin": "https://allowed.example.com"})
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "https://allowed.example.com"

    disallowed = client.get("/health", headers={"Origin": "https://evil.example.com"})
    assert disallowed.status_code == 200
    assert "access-control-allow-origin" not in disallowed.headers


def test_sqlite_connection_is_strictly_read_only() -> None:
    with open_readonly_connection(SNAPSHOT_DB_PATH) as conn:
        with pytest.raises(sqlite3.OperationalError):
            conn.execute("INSERT INTO api_metadata (key, value) VALUES ('x', 'y')")
