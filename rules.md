# Working Rules: `fin_data_api`

## 1. Core Portfolio Working Rules
1. **Business problem first:** The README opens with the enterprise data-consistency problem (eliminating copied spreadsheets across analysts) and the governed integration solution.
2. **Own the logic (3-question spec):** Before implementing each endpoint, auth check, or refresh job, specify:
   - What does it receive (request params, headers, upstream data)?
   - What does it return (response schema, HTTP status codes)?
   - What are the steps in plain English?
3. **Verify against sources, never against agent prose:** Verify served API figures directly against upstream validated datasets, test auth failures explicitly, and verify live OpenAPI `/docs` and consumer queries.
4. **Measure results:** Measure endpoint latency (p50/p95 and cold-start behavior via simple load test), test counts, and contract test results. Report unmeasured items honestly.
5. **Security habits:**
   - **Never** commit API keys, tokens, or `.env` files to git.
   - Store hashed API keys only (never plaintext keys in code or DB).
   - Keep admin/deploy secrets in GitHub Secrets or host env vars in a terminal the coding agent does not use.
   - Enforce `gitleaks` pre-commit hook and least-privilege GitHub Actions workflow tokens.
   - No secrets or raw auth headers in application logs.
6. **Honest limitations:** README must document free-tier cold-start latency, read-only scope, refresh cadence, and single-service vs. enterprise warehouse differences.
7. **Definition of Done:**
   - README (problem, architecture, measured latency/results, limitations)
   - Live deployed URL with OpenAPI `/docs`
   - Unit tests, OpenAPI contract tests, auth rejection tests, and load test results with CI green + automated deploy on merge
   - Working consumer demo (Power BI or Excel web query)
   - Governance artifacts in repo (1-page requirements note, integration-patterns note, RAID log, security note, 1-page status report, lessons learned)
   - Written 2-minute interview explanation + resume bullet with measured numbers
8. **Time-boxing:** One phase per focused 2–3 hour session. Strictly cap scope at **read-only, 3 core data endpoints** (+ `/health`).

## 2. Ownership Boundary
- **Muhammad writes/decides directly:**
  - 1-page business requirements note
  - API endpoint, pagination, filtering, and response contract design
  - Integration-patterns note (REST, webhooks, batch file transfer, bank data warehouse integration)
  - Security design decisions (API key hashing, rate limits, CORS policy)
  - RAID log (Risks, Assumptions, Issues, Dependencies) and Jira / GitHub Projects tracking
  - 1-page governance status report and lessons learned
- **AI / Coding Agent builds:**
  - FastAPI application scaffolding and Pydantic models
  - Dockerfile and container configuration
  - Unit tests, OpenAPI schema contract tests, and simple load test script
  - GitHub Actions CI/CD (test + deploy on merge + scheduled refresh workflow)

## 3. Scope & Security Guardrails
- **Read-Only API:** No POST/PUT/DELETE mutation endpoints for financial data—strictly `GET` endpoints for trusted consumption.
- **3-Endpoint Cap:** Keep v1 focused on `/v1/funds`, `/v1/signals`, and `/v1/financials/{ticker}` (plus `/health` and `/docs`) to prevent scope creep.
- **Auth Verification Gate:** Requests without a valid API key must be proven to fail with `401`/`403` in both automated tests and live deployment checks.
