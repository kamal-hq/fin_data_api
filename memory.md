# Project Memory: `fin_data_api`

## 1. Current State
- **Stage:** Local v1.0.0 Build & Governance Closeout Complete (`main`).
- **Schedule Position:** Project 3 of 3 built (`fin_data_api` follows `retention_roi_analytics` and `fin_report_pipeline`).
- **Next Action (User):** Push `fin_data_api` to GitHub, connect `render.yaml` on Render Free Tier, configure `API_KEY_HASHES` and `RENDER_DEPLOY_HOOK_URL`, and re-run `tests/load/run_load_test.py --base-url <RENDER_URL>` to record live cloud cold-start latency.

## 2. Locked Decisions Log
| Date | Decision | Rationale |
| --- | --- | --- |
| 2026-12-15 | **ADR-001: Render Free Web Service (`render.yaml`, Docker)** | 512 MB RAM, 0.1 CPU, 750 free instance hrs/month, Docker support; 15-min inactivity spin-down (~50–60s cold start) documented honestly. |
| 2026-12-15 | **ADR-002: GitHub Projects** | Sprint/milestone plan (`docs/governance/delivery_plan.md`) co-located with repo issues and GitHub Actions CI. |
| 2026-12-15 | **ADR-003: Bundled Read-Only SQLite Snapshot (`data/api_snapshot.db`)** | 116 KB snapshot synced atomically via `scripts/sync_upstream.py`, zero managed DB limits, self-contained CI, opened with `?mode=ro`. |
| 2026-12-15 | **ADR-004: Both Power BI Web & Excel Power Query + Python Client** | Parameterized `.pq` scripts avoid hardcoded keys; Python `httpx` demo (`client_demo.py`) provides repeatable HTTP verification. |

## 3. Lessons Carried Forward & New Lessons
1. **Strict secret hygiene:** Never expose keys in code, configs, `.pq` files, CI logs, or terminal sessions; only SHA-256 hashes live in `API_KEY_HASHES`.
2. **No local-only CI dependencies:** Tests run against committed `data/api_snapshot.db`; optional cross-check against `../fin_report_pipeline/data/fin_report.db` executes locally when present and skips cleanly in CI.
3. **Subprocess pipe hygiene in benchmarks:** Always drain or redirect `DEVNULL` for child server stdio under concurrent HTTP load tests so Windows pipe buffers cannot stall Uvicorn.

## 4. Measured Results Ledger
| Metric | Value | How Verified / Notes |
| --- | --- | --- |
| Upstream sync reconciliation (Project 2) | **`$0.00` revenue delta** (`115` rows, `$1,108,643,298,000.00`) | `python scripts/sync_upstream.py` vs. `fin_report.db` |
| Unit + Security Hygiene + OpenAPI Contract tests | **20 / 20 PASS (`1.52s`)** | `python -m pytest -v` |
| Auth rejection tests (`401` missing / `403` invalid / fail-closed) | **7 / 7 PASS** (unit + `client_demo.py` live `401`) | `tests/unit/test_api.py` & `docs/consumers/client_demo.py --spawn-local` |
| Warm local HTTP latency (`200` req, concurrency `10`) | **82.9 req/s (`p50=103.73 ms`, `p95=229.73 ms`)** | `tests/load/run_load_test.py --spawn-local` (`docs/load_test_report.md`) |
| Live Render public URL, `/docs`, cold-start & CI badge | *Pending user GitHub push & Render connect* | Blueprint `render.yaml` & `.github/workflows/ci.yml` ready |
