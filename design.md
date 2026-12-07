# Design Specification: Financial Data API and Cloud Integration

## 1. Business Problem
Analysts across a bank or research team need the same trusted, reconciled numbers (institutional holdings, convergence signals, financial ratios) without emailing copied spreadsheets that drift out of sync.
**Solution:** A secured, read-only cloud API serving validated datasets from Projects 1, 2, and 5 to downstream BI tools (Power BI / Excel), built and delivered with formal program governance artifacts.

## 2. Build & Governance Workstreams

### 1. Requirements & Program Governance Design
- **1-Page Requirements Note:** Business users, functional/non-functional requirements, SLA/latency expectations, and scope boundaries.
- **Architecture Diagram:** End-to-end upstream ingestion, API layer, security controls, cloud host, and BI consumers.
- **Integration-Patterns Note:** Compare REST APIs, webhooks, and batch file transfers, and explain how this pattern connects to an enterprise bank data warehouse.
- **RAID Log:** Living register of **R**isks, **A**ssumptions, **I**ssues, and **D**ependencies (e.g., upstream P2/P5 schemas, free-tier host limits).
- **Delivery Plan:** Tracked in **Jira Free** or **GitHub Projects**.

### 2. Read-Only API Service (FastAPI)
- `GET /health` — Service health and dataset freshness/version metadata.
- `GET /v1/funds` — Validated 13F institutional fund holdings/summaries (from P1/P5).
- `GET /v1/signals` — Validated Smart Money Convergence signals with filters & pagination (from P1/P5).
- `GET /v1/financials/{ticker}` — Validated canonical financials & ratios by ticker (from P2).
- **Capabilities:** Pagination (`limit`/`offset` or cursor), query filters, strict Pydantic input/output validation, and auto-generated OpenAPI documentation (`/docs`).

### 3. Security Controls
- **Authentication:** Hashed API keys (verified via constant-time hash comparison).
- **Abuse & Boundary Controls:** Rate limiting, strict input validation, explicit CORS rules, zero secrets in repo/logs, and a short **Security Note** documenting the threat model and controls.

### 4. Cloud Deployment & Automated Refresh
- **Containerization:** Minimal `Dockerfile` running FastAPI (e.g., Uvicorn/Gunicorn).
- **Hosting:** Free-tier cloud host (selected in Phase 0 after verifying current resource limits and cold-start behavior).
- **Observability & Refresh:** Structured request/error logs (no secrets) + scheduled data refresh via GitHub Actions or host scheduler.

### 5. Consumers & Event Notification
- **BI Consumer:** Power BI or Excel web query authenticated against the live deployed API.
- **Upstream Notification:** Hook/notification triggered when Project 5 (`sec_13f_autopilot`) publishes a new quarter of 13F data.

### 6. Quality & Delivery Automation
- Unit tests (auth, pagination, filtering, validation errors)
- **Contract tests** validating responses against the generated OpenAPI schema
- Simple **load test** measuring p50/p95 latency (and noting cold starts)
- **Deploy-on-merge** CI/CD workflow

### 7. Governance Closeout Artifacts
- **1-Page Status Report** (milestones, RAG status, measured metrics, RAID summary)
- **Lessons Learned** note

## 3. Acceptance Criteria Checklist
- [ ] Live public URL serving interactive OpenAPI documentation (`/docs`).
- [ ] Authentication verified: requests without a valid API key are rejected (`401`/`403`).
- [ ] Latency measured via load test and documented honestly.
- [ ] Automated CI tests + deploy-on-merge pipeline green.
- [ ] At least one live consumer working (Power BI or Excel web query).
- [ ] Upstream new-quarter notification from Project 5 wired and tested.
- [ ] RAID log, requirements note, integration-patterns note, security note, status report, and lessons learned committed in repo.

## 4. Key Risks & Mitigations
| Risk | Mitigation |
| --- | --- |
| Free-tier host limits & cold starts | Benchmark cold-start vs. warm latency before finalizing host; document honestly in README. |
| Accidental secret/key exposure | Store only hashed API keys; enforce `gitleaks` pre-commit hook and env-var injection only. |
| Scope creep (auth systems, write APIs, extra endpoints) | Lock v1 strictly to read-only `GET` with 3 core data endpoints + `/health`. |
| Upstream schema drift from P1/P2/P5 | Define explicit read contracts and run OpenAPI + data contract tests in CI. |
