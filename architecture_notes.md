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
├── render.yaml               # Render Free Web Service Docker blueprint
├── requirements.txt          # Runtime & test dependencies
├── scripts/
│   ├── sync_upstream.py      # Sync P2 SQLite + P1/P5 13F contract JSON -> snapshot DB
│   ├── generate_api_key.py   # Generate random API key + SHA-256 hash
│   └── notify_new_quarter.py # Project 5 repository_dispatch trigger
├── docs/
│   ├── consumers/            # Power BI & Excel Power Query M-code + client demo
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
| ADR-001 | Free-tier cloud hosting provider | **Locked** | **Render Free Web Service** (Docker via `render.yaml`, 512 MB RAM, ~0.1 CPU, 750 free instance hrs/month, stateless, 15-min inactivity spin-down with ~50–60s cold start). |
| ADR-002 | Delivery tracking tool | **Locked** | **GitHub Projects** (sprint backlog and milestone plan documented in `docs/governance/delivery_plan.md`, co-located with repo, issues, and CI). |
| ADR-003 | API runtime data store | **Locked** | **Bundled read-only SQLite snapshot** (`data/api_snapshot.db`) refreshed via `scripts/sync_upstream.py` and GitHub Actions (zero external DB cost, fast warm queries, self-contained CI). |
| ADR-004 | Primary BI consumer demonstration | **Locked** | **Both Power BI Web Connector and Excel Power Query** (`From Web` sharing documented M-code in `docs/consumers/`, plus executable Python `httpx` verification client). |
