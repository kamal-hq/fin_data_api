# `fin_data_api` — Financial Data API and Cloud Integration

[![CI & Deploy Hook](https://img.shields.io/badge/CI-pytest%20%2B%20Docker%20smoke-blue)](#7-verification--measured-results)
[![License: Public Portfolio](https://img.shields.io/badge/scope-read--only%20GET%20v1-green)](#3-api-endpoints--contract)

## 1. Business Problem & Solution
Finance, research, and BI teams routinely email static CSV and Excel exports of institutional holdings and financial ratios across desks. Within days, copied spreadsheets drift out of sync across versions and manual formulas.

**Solution:** `fin_data_api` exposes **one secured, read-only REST API** backed by upstream reconciled datasets — SEC XBRL company financials and TTM peer ratios from Project 2 (`fin_report_pipeline`), plus institutional 13F fund flows and Smart Money Convergence signals modeled after Projects 1 & 5 (`sec_13f_analyzer` / `sec_13f_autopilot`) — ready for direct consumption by **Power BI Desktop**, **Excel Power Query**, and programmatic HTTP clients, and governed with consulting-style delivery documentation.

---

## 2. Architecture
```text
+-------------------------------+     +-------------------------------+
| Upstream: Projects 1 & 5      |     | Upstream: Project 2           |
| sec_13f_analyzer / autopilot  |     | fin_report_pipeline           |
| (13F funds/signals contract   |     | (Live validated SQLite DB:    |
|  + live export sync CLI)      |     |  KO, PEP, MDLZ, KDP, MNST)    |
+---------------+---------------+     +---------------+---------------+
                |                                     |
                |  sec_13f_new_quarter Dispatch       | scripts/sync_upstream.py
                +-----------------+-------------------+
                                  v
                +-------------------------------------+
                | Bundled Read-Only SQLite Snapshot   |
                | (data/api_snapshot.db, 116 KB,      |
                |  $0.00 revenue sync reconciliation) |
                +-----------------+-------------------+
                                  |
                                  v
+---------------------------------------------------------------------+
| Containerized FastAPI Service (Docker + Render Free Blueprint)      |
|                                                                     |
|  [CORS] -> [JSON Access Log] -> [Rate Limiter 429] -> [SHA-256 Key] |
|                                                                     |
|  - GET /health                   (public freshness & row counts)    |
|  - GET /docs                     (interactive OpenAPI UI)           |
|  - GET /v1/funds                 (paginated/filtered 13F summaries) |
|  - GET /v1/signals               (Smart Money Convergence signals)  |
|  - GET /v1/financials/{ticker}   (statements, margins, TTM ratios)  |
+---------------------------------+-----------------------------------+
                                  |
                 +----------------+----------------+
                 v                                 v
+---------------------------------+   +-------------------------------+
| BI & HTTP Consumers             |   | Delivery Governance & QA      |
| - Power BI Web Connector (.pq)  |   | - 20 Pytest + OpenAPI Tests   |
| - Excel Power Query (.pq)       |   | - Concurrent Load Benchmark   |
| - Verified Python httpx Client  |   | - Requirements, RAID, RAG, Sec|
+---------------------------------+   +-------------------------------+
```

---

## 3. API Endpoints & Contract
All `/v1/*` routes are strictly **read-only `GET`** and require an `X-API-Key` header (`401` if missing, `403` if invalid or if `API_KEY_HASHES` is unset).

| Method & Path | Auth | Key Filters & Features | Provenance in Snapshot |
| --- | --- | --- | --- |
| `GET /health` | Public | Returns service status, dataset version, UTC refresh timestamp, source statuses, and row counts. | Live snapshot metadata |
| `GET /v1/funds` | `X-API-Key` | Filter by `quarter`, `institution_type`, `min_aum_usd_m`, `search`; allowlisted sorting & `limit`/`offset` pagination. | Contract fixture modeling P1/P5 (`is_contract_fixture: true`) |
| `GET /v1/signals` | `X-API-Key` | Filter by `quarter`, `ticker`, `signal_type`, `min_funds_buying`, `cross_category_only`; allowlisted sorting & pagination. | Contract fixture modeling P1/P5 (`is_contract_fixture: true`) |
| `GET /v1/financials/{ticker}` | `X-API-Key` | Case-insensitive ticker (`KO`, `PEP`, `MDLZ`, `KDP`, `MNST`), filter by `fiscal_year`, `fiscal_quarter`, `from_period`, `to_period`. Returns `404` with available tickers if unknown. | **Live sync** from Project 2 `fin_report.db` (`2021-Q1`–`2026-Q3`, 115 rows) |

---

## 4. Security Controls
- **Hashed API Keys Only:** Raw keys are never stored in code, repo, or DB; server reads comma-separated SHA-256 hex digests from `API_KEY_HASHES` and checks them in constant time (`hmac.compare_digest`), failing closed (`403`) if unconfigured.
- **Abuse & Transport Protections:** Thread-safe sliding-window rate limiter (`429` + `Retry-After` + `X-RateLimit-*`), explicit `CORS_ALLOWED_ORIGINS` (`GET` only), security response headers, SQLite opened strictly read-only (`?mode=ro`), non-root container user (`appuser`), least-privilege GitHub Actions (`permissions: contents: read`), and `gitleaks` pre-commit hook.
- **Zero-Secret Logs:** JSON request logs record only `request_id`, `path`, `status_code`, `duration_ms`, and an 8-character hash prefix (`key_id`).

---

## 5. Governance & Integration Artifacts
- [1-Page Business & Technical Requirements](docs/governance/requirements.md)
- [Integration Patterns & Bank DWH Note](docs/governance/integration_patterns.md)
- [Security Threat Model & Key Runbook](docs/governance/security_note.md)
- [Living RAID Log](docs/governance/raid_log.md)
- [GitHub Projects Delivery Plan](docs/governance/delivery_plan.md)
- [1-Page RAG Status Report](docs/governance/status_report.md)
- [Lessons Learned](docs/governance/lessons_learned.md)
- [Walkthrough & Interview Kit](docs/walkthrough_and_interview_kit.md)

---

## 6. Quickstart (Local Verification & Render Deployment)
```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. (Optional) Re-sync snapshot from Project 2 DB + 13F JSON export
python scripts/sync_upstream.py

# 3. Generate a local API key + SHA-256 hash
python scripts/generate_api_key.py

# 4. Set hash in env and run locally
$env:API_KEY_HASHES = "<PASTE_SHA256_HASH>"
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- **Interactive OpenAPI Docs:** `http://127.0.0.1:8000/docs`
- **Power BI & Excel Power Query Guide:** [powerbi_and_excel_guide.md](docs/consumers/powerbi_and_excel_guide.md) (shared M scripts: [power_query_financials.pq](docs/consumers/power_query_financials.pq), [power_query_signals.pq](docs/consumers/power_query_signals.pq))
- **Render Deployment:** Push repo to GitHub -> New Blueprint on Render (`render.yaml`) -> set secret `API_KEY_HASHES` in Render -> optionally add `RENDER_DEPLOY_HOOK_URL` to GitHub Secrets for auto-deploy on merge and `sec_13f_new_quarter` dispatch.

---

## 7. Verification & Measured Results
All verification checks below were executed cleanly against the built repository:

| Check | Measured Result | Details |
| --- | --- | --- |
| Automated Test Suite (`pytest -v`) | **20 / 20 PASS (`1.52s`)** | Auth `401`/`403`/fail-closed, filtering, pagination, `KDP` reconciliation, `404`/`422`/`405`, `429` rate limit, CORS, `?mode=ro` write block, zero-secret logs, OpenAPI contract validation. |
| Upstream Sync Reconciliation | **`$0.00` revenue delta** | `5` companies, `5` peer summaries, `115` quarterly rows synced from `fin_report.db` (`$1,108,643,298,000.00` cumulative revenue across rows); `14` fund-quarters & `12` convergence signals loaded into `116.0 KB` `data/api_snapshot.db`. |
| Local Concurrent Load Benchmark (`200` req, conc `10`) | **82.9 req/s (`p50=103.73 ms`, `p95=229.73 ms`)** | `200/200` HTTP 200 responses (`min=35.6 ms`, `p99=246.29 ms`, `max=254.34 ms`) against local single-worker Uvicorn ([load_test_report.md](docs/load_test_report.md)). |
| Live Consumer Demo (`client_demo.py --spawn-local`) | **PASS (`exit 0`)** | Verified `GET /health`, `401` unauthenticated rejection, and live payloads across `/v1/funds`, `/v1/signals`, and `/v1/financials/KO` (`2026-Q3`). |
| P5 New-Quarter Dispatch (`notify_new_quarter.py --dry-run`) | **PASS (`exit 0`)** | Validated `sec_13f_new_quarter` GitHub `repository_dispatch` JSON envelope. |

---

## 8. Honest Limitations & Pending Cloud Steps
- **Live Render URL & Cold-Start Latency:** Not yet measured end-to-end because the repository has not yet been pushed to GitHub / linked to a Render account. On Render's Free Tier (512 MB RAM, 0.1 CPU, 15-min inactivity spin-down), expect a **~50–60s cold start** on the first request after idle; both Power Query scripts configure a 90s HTTP timeout for this reason.
- **13F Dataset Provenance:** While `/v1/financials/{ticker}` serves live synced Project 2 figures (`KO`, `PEP`, `MDLZ`, `KDP`, `MNST`), `/v1/funds` and `/v1/signals` ship with `data/seed_13f_contract.json` (`is_contract_fixture: true`) because Projects 1 & 5 reside in separate local repositories. Running `python scripts/sync_upstream.py --p1-json <export.json>` swaps in live 13F exports with zero API code changes.
- **Local Docker CLI:** Docker Desktop is not installed on the development laptop; Docker image build + container smoke checks are configured in [ci.yml](.github/workflows/ci.yml) to run on GitHub Actions Linux runners.
