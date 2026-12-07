# Architecture Notes: `fin_data_api`

## 1. System & Integration Architecture

```text
+-------------------------------+     +-------------------------------+
| Upstream: Projects 1 & 5      |     | Upstream: Project 2           |
| sec_13f_analyzer / autopilot  |     | fin_report_pipeline           |
| (Validated 13F funds/signals) |     | (Validated ticker financials) |
+---------------+---------------+     +---------------+---------------+
                |                                     |
                |  New-Quarter Notification           |
                +-----------------+-------------------+
                                  |
                                  v
                +-------------------------------------+
                | Scheduled Refresh / Sync            |
                | (GitHub Actions / Host Scheduler)   |
                +-----------------+-------------------+
                                  |
                                  v
+---------------------------------------------------------------------+
| Containerized FastAPI Service (Free-Tier Cloud Host)                |
|                                                                     |
|  [CORS] -> [Rate Limiter] -> [Hashed API Key Auth] -> [Pydantic]    |
|                                                                     |
|  Endpoints:                                                         |
|   - GET /health                   (public health & freshness)       |
|   - GET /docs                     (OpenAPI specification UI)        |
|   - GET /v1/funds                 (paginated/filtered 13F funds)    |
|   - GET /v1/signals               (convergence signals)             |
|   - GET /v1/financials/{ticker}   (canonical statements & ratios)   |
+---------------------------------+-----------------------------------+
                                  |
                 +----------------+----------------+
                 v                                 v
+---------------------------------+   +-------------------------------+
| BI Consumers                    |   | Quality & Governance          |
| - Power BI Web Connector        |   | - Pytest + OpenAPI Contract   |
| - Excel Power Query (Web)       |   | - Load Test (p50/p95 latency) |
+---------------------------------+   | - RAID Log & Status Report    |
                                      +-------------------------------+
```

## 2. Proposed Repository Layout (Once Build Begins)
```text
fin_data_api/
├── context.md
├── rules.md
├── design.md
├── architecture_notes.md
├── phase_log.md
├── memory.md
├── README.md
├── app/
│   ├── main.py               # FastAPI app, CORS, middleware wiring
│   ├── auth.py               # Hashed API key verification
│   ├── rate_limit.py         # Request rate-limiting middleware
│   ├── schemas.py            # Pydantic response & query models
│   ├── db.py                 # Read-only data access layer
│   └── routers/              # health, funds, signals, financials
├── data/                     # Small committed sample/fixture DB for tests
├── tests/
│   ├── unit/                 # Auth, validation, pagination, filters
│   ├── contract/             # OpenAPI schema contract tests
│   └── load/                 # Latency benchmark script
├── docs/
│   └── governance/
│       ├── requirements.md
│       ├── integration_patterns.md
│       ├── security_note.md
│       ├── raid_log.md
│       ├── status_report.md
│       └── lessons_learned.md
├── Dockerfile
└── .github/workflows/        # CI tests, contract checks, deploy on merge, refresh
```

## 3. Architecture Decision Records (ADR)
| ID | Decision | Status | Chosen Option & Rationale |
| --- | --- | --- | --- |
| ADR-001 | Free-tier cloud hosting provider | Open | Evaluate current free-tier limits, sleep/cold-start behavior, and Docker support in Phase 0. |
| ADR-002 | Delivery tracking tool | Open | Jira Free vs. GitHub Projects for sprints, dependencies, and status reporting. |
| ADR-003 | API runtime data store | Open | Bundled read-only SQLite snapshot refreshed via CI vs. free-tier managed DB. |
| ADR-004 | Primary BI consumer demonstration | Open | Power BI Web query vs. Excel Power Query (or both if quick). |
