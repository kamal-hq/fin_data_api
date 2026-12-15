# Enterprise Integration Patterns & Bank DWH Context

## 1. Choosing the Right Integration Pattern
An analytics platform rarely uses only one integration mechanism. Below is how `fin_data_api` evaluates and combines **REST APIs**, **Webhooks / Event Dispatch**, and **Batch File Transfers**:

| Dimension | Synchronous REST API (`fin_data_api`) | Event / Webhook Notification (`sec_13f_new_quarter`) | Batch File Transfer / ETL (`sync_upstream.py` / SFTP) |
| --- | --- | --- | --- |
| **Direction** | Consumer-initiated Pull (`GET`) | Producer-initiated Push (`POST` event) | Scheduled Bulk Extract & Load |
| **Best Use Case** | Analysts & BI tools querying filtered slices on demand with strict governance | Signaling downstream pipelines immediately when a new SEC quarter lands | Moving complete analytical warehouses or raw historical snapshots |
| **Latency Profile** | Low milliseconds when warm (seconds to ~60s on free-tier cold start) | Near real-time trigger (`seconds` after filing detection) | Minutes to hours (scheduled nightly/quarterly batch) |
| **Contract & Coupling** | Strong OpenAPI JSON schema + HTTP status codes (`401`/`403`/`404`/`422`/`429`) | Lightweight event envelope (`event_type`, `quarter`, `source_repo`) | File schema + reconciliation totals (`$0.00` delta checks) |
| **Role in `fin_data_api`** | Serves `/v1/funds`, `/v1/signals`, `/v1/financials/{ticker}` to Power BI & Excel | Project 5 (`sec_13f_autopilot`) emits `repository_dispatch` (`sec_13f_new_quarter`) to GitHub Actions | `scripts/sync_upstream.py` reconciles Project 2 SQLite + 13F snapshot into immutable `data/api_snapshot.db` |

---

## 2. How This Connects to an Enterprise Bank Data Warehouse (DWH)
In a regulated banking or asset-management architecture (e.g., Snowflake/BigQuery/Oracle DWH behind an internal API gateway), analysts never query raw staging tables or transactional core systems directly:

```text
+-----------------------+      Batch / CDC       +---------------------------+
| Source Systems        | ---------------------> | Enterprise Bank DWH       |
| (SEC EDGAR, Core      |                        | Bronze -> Silver ->       |
|  Banking, Treasury)   |                        | Reconciled Gold Marts     |
+-----------------------+                        +-------------+-------------+
                                                               |
                       New-Quarter Webhook /                   | Atomic Snapshot /
                       Control-M Trigger                       | Read-Only Replica
                                                               v
+-----------------------+     Hashed API Key     +---------------------------+
| BI & Internal Apps    | <--------------------- | Internal API Layer        |
| (Power BI, Excel,     |    Rate-Limited GET    | (Gateway / FastAPI +      |
|  Risk Workbooks)      |                        |  OpenAPI Contract + Logs) |
+-----------------------+                        +---------------------------+
```

### Key Enterprise Principles Mirrored in `fin_data_api`
1. **Single Version of the Truth (Gold Mart Exposure):** The API exposes **already-reconciled marts** (`mart_quarterly_financials`, `mart_peer_comparison`, reconciled 13F totals) rather than raw XML/XBRL filings. Consumers cannot re-invent conflicting definitions of Free Cash Flow or Return on Equity.
2. **Event-Driven Freshness + Atomic Swap:** When Project 5 detects and validates a new SEC 13F quarter, it triggers a `repository_dispatch` webhook (`scripts/notify_new_quarter.py`), causing GitHub Actions to validate, rebuild `api_snapshot.db` atomically, and trigger a fresh container deployment — mirroring enterprise metadata-driven orchestration without polling downstream tables continuously.
3. **Zero-Trust Read-Only Boundary:** Consumers authenticate with scoped API keys, hit read-only connections (`sqlite3` `?mode=ro`), are rate-limited to protect shared capacity, and leave structured audit trails without exposing credentials in logs or spreadsheets.
