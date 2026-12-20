# 1-Page Governance Status Report (`fin_data_api`)

- **Reporting Date:** 2026-12-20
- **Program / Project:** Financial Data API and Cloud Integration (`fin_data_api` — v1.0.0 Production Live)
- **Sponsor / Owner:** Muhammad Kamal
- **Overall Program RAG Status:** **GREEN (Live on Render Free Tier)**
  - **Core Build, Security, Sync & Test Gates:** **GREEN** (`20/20` automated tests pass, `$0.00` upstream revenue reconciliation delta, GitHub Actions CI + Docker smoke build green).
  - **External Cloud Hosting & Live GUI Consumer:** **GREEN** (live at `https://fin-data-api.onrender.com`, Render `API_KEY_HASHES` & GitHub `RENDER_DEPLOY_HOOK_URL` wired, live `/docs` auth verified, warm cloud load test `50/50 HTTP 200`, and Power BI Desktop live Power Query refresh verified).

---

## 1. Milestone & Scope Tracking
| Milestone | Status | Summary |
| --- | --- | --- |
| M1: Foundation & Governance | **GREEN** | ADRs locked (Render Free Docker, GitHub Projects, bundled read-only SQLite, Power BI + Excel); requirements, integration patterns, security note, RAID log, and delivery plan committed. |
| M2: Core API & Security Controls | **GREEN** | Read-only FastAPI app across `/health`, `/v1/funds`, `/v1/signals`, `/v1/financials/{ticker}`; SHA-256 + `hmac.compare_digest` auth (`401`/`403`/fail-closed), `429` rate limit, CORS, structured JSON logs, SQLite `?mode=ro`. |
| M3: Cloud, CI/CD & BI Consumers | **GREEN** | Non-root `Dockerfile`, `render.yaml`, least-privilege CI/CD + `refresh_data.yml`, P5 `repository_dispatch` trigger (`--dry-run` verified), Power Query `.pq` scripts & verified Python `httpx` demo. |
| M4: Verification & Closeout | **GREEN** | `20/20` pytest pass, GitHub Actions CI + Docker smoke green, live Render deploy verified (`https://fin-data-api.onrender.com/docs`), warm cloud load test passed (`7.6 req/s`, `p50=448.26 ms`, `p95=1,239.42 ms`, `50/50 HTTP 200`), and Power BI Desktop live consumer verified (`docs/consumers/powerbi_live_preview.png`). |

---

## 2. Key Measured Quality & Performance Metrics
| Metric | Result | Evidence / Context |
| --- | --- | --- |
| Automated Test Suite | **20 / 20 PASS (`1.52s`)** | Unit (`test_api.py`), security hygiene (`test_security_hygiene.py`), OpenAPI contract (`test_openapi_contract.py`); GitHub Actions CI green. |
| Upstream Sync Reconciliation (Project 2) | **`$0.00` discrepancy** | `5` companies, `5` peer summaries, `115` quarterly rows (`2021-Q1`–`2026-Q3`), total revenue `$1,108,643,298,000.00`. |
| Auth Rejection Gate | **Verified (`401` / `403`)** | Verified in pytest, CI Docker smoke build, and live Render Swagger UI (`GET /v1/financials/KO` returned `401` unauthenticated, `200` with `X-API-Key`). |
| Local Concurrent Load Test (200 req, conc=10) | **82.9 req/s, `p50=103.73 ms`, `p95=229.73 ms`** | Measured on local single-worker Uvicorn (`127.0.0.1`); `200/200` HTTP 200s (`docs/load_test_report.md`). |
| Live Render Cloud Load Test (50 req, conc=5) | **7.6 req/s, `p50=448.26 ms`, `p95=1,239.42 ms`** | Measured on `https://fin-data-api.onrender.com` (`2026-12-20T16:13:24Z`); `50/50` HTTP 200s (`docs/load_test_report.md`). |
| Live Render Cold-Start Latency (~17 min idle) | **`25.57 s` (`25.566 s`)** | `GET https://fin-data-api.onrender.com/health` measured at `2026-12-20T16:45Z` (`docs/load_test_report.md`). |

---

## 3. Top Active RAID Summary
- **Risk R-01 (Cold Starts):** Render Free Tier spins down after 15 minutes (measured **`25.57 s`** cold start after `~17 min` idle on `2026-12-20T16:45Z`); Power Query configures `Timeout = #duration(0, 0, 90, 0)` for headroom.
- **Issue I-01 / I-02 (Local Docker & Desktop 13F Repos):** Local Windows environment lacks Docker CLI (covered in Ubuntu GitHub Actions CI, now green); Projects 1 & 5 sit outside workspace (`seed_13f_contract.json` cleanly marked `is_contract_fixture=true`, swappable via `--p1-json`).
- **Status (`API-10` — Complete):** Repo pushed to GitHub, Render Blueprint deployed live, `API_KEY_HASHES` and `RENDER_DEPLOY_HOOK_URL` configured, live warm latency measured, and Power BI live consumer verified.