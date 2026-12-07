# Project Memory: `fin_data_api`

## 1. Current State
- **Stage:** Repository initialized (Session 0).
- **Schedule Position:** Recommended #3 (last) in build order—build after `retention_roi_analytics` and `fin_report_pipeline` so upstream schemas and validated data are ready.
- **Next Action:** Phase 0 (when reached) — Verify free-tier cloud host limits/cold starts, pick Jira Free vs. GitHub Projects, and confirm upstream data contracts from P1/P2/P5.

## 2. Open Decisions
- [ ] **Free-Tier Cloud Host (ADR-001):** Check current free-tier limits, sleep timeouts, and Docker support before committing to a host.
- [ ] **Delivery Tracker (ADR-002):** Jira Free vs. GitHub Projects.
- [ ] **API Data Store Strategy (ADR-003):** Read-only SQLite artifact refreshed via GitHub Actions vs. free-tier hosted DB.
- [ ] **Primary Consumer Demo (ADR-004):** Power BI vs. Excel Power Query web connector.

## 3. Confirmed Decisions Log
*(Record finalized decisions with date and rationale here.)*

| Date | Decision | Rationale |
| --- | --- | --- |
| — | — | — |

## 4. Lessons Carried Forward (from Projects 1 & 5)
1. **Strict secret hygiene:** Never expose keys in code, configs, CI logs, or terminal sessions shared carelessly; store only hashed API keys on the server.
2. **No local-only CI dependencies:** Contract, unit, and auth tests must run cleanly in GitHub Actions against committed sample/fixture datasets.
3. **Honest measurement:** Report real warm p50/p95 latency and cold-start behavior from the load test—never claim enterprise SLAs for a free-tier deployment.

## 5. Measured Results Ledger
*(Populate strictly with observed, verified numbers after Phase 6/7—do not estimate or pre-fill.)*

| Metric | Value | How Verified / Notes |
| --- | --- | --- |
| Live API URL & `/docs` status | *Pending* | — |
| Auth rejection tests (no/bad key → 401/403) | *Pending* | — |
| Warm latency (p50 / p95 ms) & cold-start latency | *Pending* | — |
| Unit + OpenAPI contract test counts | *Pending* | — |
| Deploy-on-merge CI status | *Pending* | — |
