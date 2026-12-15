# 1-Page Business & Technical Requirements Note (`fin_data_api`)

- **Project:** Financial Data API and Cloud Integration (`fin_data_api`)
- **Owner:** Muhammad Kamal
- **Version:** 1.0 (Locked Decisions: ADR-001 Render Free Docker, ADR-002 GitHub Projects, ADR-003 Bundled Read-Only SQLite Snapshot, ADR-004 Power BI & Excel Power Query)

---

## 1. Business Problem & Objective
Across finance, research, and BI teams, analysts routinely email static CSV/Excel exports of institutional holdings and company ratios. Within days, those copies drift out of sync across versions and formulas.

**Objective:** Expose validated outputs from upstream portfolio pipelines — institutional 13F fund holdings and Smart Money Convergence signals (Projects 1 & 5) plus SEC XBRL canonical financials & TTM peer ratios (Project 2) — through one **secured, read-only REST API** consumed directly by Power BI, Excel Power Query, and programmatic clients.

---

## 2. Target Consumers (Personas)
| Persona | Need | Primary Endpoint(s) |
| --- | --- | --- |
| **FP&A / Financial Analyst** | Pull audited quarterly statements & TTM margins directly into Excel Power Query without manual EDGAR copy-paste. | `GET /v1/financials/{ticker}` |
| **Research / BI Analyst** | Refresh institutional fund flows and convergence signals inside Power BI dashboards on a repeatable schedule. | `GET /v1/funds`, `GET /v1/signals` |
| **Platform / Ops Monitor** | Verify service uptime, dataset freshness timestamp, and upstream sync lineage. | `GET /health` |

---

## 3. Functional Requirements (FR)
Scope is strictly capped at **read-only `GET` endpoints** (+ auto-generated OpenAPI docs at `/docs` and `/redoc`):

- **FR-1 (`GET /health`):** Public health endpoint returning service status, API version, dataset version/digest, last refresh timestamp (UTC), upstream source statuses, and table row counts.
- **FR-2 (`GET /v1/funds`):** Protected endpoint returning paginated 13F institutional fund summaries with filters (`quarter`, `institution_type`, `min_aum_usd_m`, `search`) and allowlisted sorting (`total_value_usd_m`, `institution_name`, `holdings_count`, `qoq_value_change_pct`).
- **FR-3 (`GET /v1/signals`):** Protected endpoint returning paginated Smart Money Convergence signals with filters (`quarter`, `ticker`, `signal_type`, `min_funds_buying`, `cross_category_only`) and allowlisted sorting.
- **FR-4 (`GET /v1/financials/{ticker}`):** Protected endpoint returning company metadata, latest peer comparison summary, and quarterly/TTM canonical financials synced from `fin_report_pipeline`, filterable by `fiscal_year`, `fiscal_quarter`, `from_period`, `to_period` (returns `404` with available tickers when unknown; `422` for malformed ticker strings).
- **FR-5 (Pagination & Contract):** Every collection response includes consistent `pagination` metadata (`total`, `limit`, `offset`, `returned`, `has_more`) and strict Pydantic v2 JSON schemas.

---

## 4. Non-Functional Requirements (NFR)
| Category | Target / Constraint |
| --- | --- |
| **Security & Auth** | Every `/v1/*` route requires `X-API-Key`; missing header -> `401`, invalid/empty configured hashes -> `403` (fail closed). Keys hashed via SHA-256 and checked via `hmac.compare_digest`. |
| **Abuse & Transport** | Per-key/IP sliding-window rate limit (default `60` req / `60s`, returning `429` + `Retry-After`), explicit CORS allowlist, security response headers, SQLite opened read-only (`?mode=ro`). |
| **Latency & Hosting** | Warm local p95 latency target `< 100 ms`. Hosted on **Render Free Tier** (512 MB RAM, ~0.1 CPU, 750 hrs/mo): honest **15-minute inactivity spin-down (~50–60s cold start)** documented upfront. |
| **Observability & CI** | Structured JSON logs (`request_id`, `path`, `status_code`, `duration_ms`, 8-char `key_id` prefix only — zero raw keys). Green CI (`pytest` unit + OpenAPI contract + Docker build smoke check). |

---

## 5. Explicit Out-of-Scope (v1.0)
- No `POST`/`PUT`/`PATCH`/`DELETE` mutation endpoints or interactive user-account sign-up / OAuth2 flows.
- No managed paid database or persistent cloud block storage (`data/api_snapshot.db` is rebuilt atomically on refresh).
- No real-time market tick streaming (quarterly SEC filing cadence).
