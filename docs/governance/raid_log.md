# Program RAID Log (`fin_data_api`)

Living register of **R**isks, **A**ssumptions, **I**ssues, and **D**ependencies. Maintained as part of Phase 1–7 delivery governance.

---

## 1. Risks
| ID | Description | Likelihood | Impact | Mitigation / Contingency | Owner | Status |
| --- | --- | --- | --- | --- | --- | --- |
| **R-01** | Render Free Tier spins down after 15 min of inactivity, causing ~50–60s cold starts for analysts opening Power BI/Excel in the morning. | High | Medium | Document warm vs. cold behavior honestly; tune Power Query timeouts; optionally schedule light morning keep-alive within 750 hrs/mo budget without consuming 100% quota unnecessarily. | Muhammad | Active (Accepted) |
| **R-02** | Accidental commit of API keys or deploy hook tokens in repo/consumer `.pq` scripts. | Medium | High | Store SHA-256 hashes only in `API_KEY_HASHES`; `.gitignore` blocks `.env*`; `gitleaks` pre-commit hook; Power Query M scripts use parameter prompts (`ApiKeyParam`) rather than hardcoded strings; CI hygiene tests scan `app/` and `render.yaml`. | Muhammad | Mitigated |
| **R-03** | Upstream schema drift between Project 2 (`fin_report_pipeline`), Projects 1 & 5 (`sec_13f_*`), and API responses. | Medium | High | Lock explicit read schema in `scripts/sync_upstream.py` with post-sync reconciliation (`$0.00` delta) and validate live payloads against Pydantic schemas in `tests/contract/test_openapi_contract.py`. | Muhammad | Mitigated |
| **R-04** | Scope creep (user authentication flows, write endpoints, extra marts delaying MVP). | Medium | Medium | Enforce strict v1.0 contract cap: `GET`-only across `/health`, `/v1/funds`, `/v1/signals`, `/v1/financials/{ticker}`. Defer additional endpoints to v1.1 backlog. | Muhammad | Closed |
| **R-05** | Free-tier 512 MB RAM exhaustion during large unfiltered payloads or concurrent pandas imports. | Low | Medium | Keep runtime dependencies ultra-lean (FastAPI + stdlib `sqlite3`, NO pandas/numpy in container); cap `limit <= 100` on all list endpoints. | Engineering | Mitigated |

---

## 2. Assumptions
| ID | Assumption | Validation Method | Status |
| --- | --- | --- | --- |
| **A-01** | SEC 13F and XBRL financial metrics served by the API are strictly public regulatory filings; no PII or proprietary client trades exist in `api_snapshot.db`. | Verify schema & seed dataset contain only CIKs, tickers, and aggregate reported figures. | Validated |
| **A-02** | Render Free Tier offers 750 free instance hours/month and supports custom Docker images built from `Dockerfile` + `render.yaml`. | Verified against Render Free Tier specs prior to ADR-001 lock. | Validated |
| **A-03** | Read-only SQLite snapshot (<300 KB) satisfies quarterly/daily financial BI refresh cadences without needing a managed PostgreSQL instance. | Verify snapshot size and warm p95 query latency under local load test. | Validated |

---

## 3. Issues
| ID | Description | Severity | Resolution / Next Action | Status |
| --- | --- | --- | --- | --- |
| **I-01** | Windows development laptop does not have Docker Desktop / `docker` CLI installed locally. | Low | Dockerfile & container smoke test (`docker build` + `curl /health` + `401` probe) run automatically on Ubuntu runners in `.github/workflows/ci.yml` and on Render build servers. | Mitigated |
| **I-02** | Projects 1 & 5 (`sec_13f_analyzer`, `sec_13f_autopilot`) live in separate Desktop repositories outside this workspace. | Medium | Bundle schema-accurate contract seed (`data/seed_13f_contract.json`) with clear `is_contract_fixture=true` metadata + CLI support in `scripts/sync_upstream.py --p1-json` and `scripts/notify_new_quarter.py` to swap live 13F exports without code changes. | Mitigated |
| **I-03** | Live Render public URL and end-to-end cloud cold-start timing require interactive Render/GitHub account linking. | Medium | All deployment Blueprint (`render.yaml`), CI deploy hook, and load test harness (`--base-url`) are ready; Muhammad pushes repo & connects Render after local closeout. | Open (User Action) |

---

## 4. Dependencies
| ID | Dependency | Type | Impact if Delayed | Tracking |
| --- | --- | --- | --- | --- |
| **D-01** | `fin_report_pipeline/data/fin_report.db` (Project 2) | Internal Upstream | Real company financials for `KO`, `PEP`, `MDLZ`, `KDP`, `MNST` synced directly into `data/api_snapshot.db`. | **Resolved** (synced) |
| **D-02** | Project 1/5 exported 13F JSON snapshot | Internal Upstream | Currently backed by `data/seed_13f_contract.json`; live swap ready via `scripts/sync_upstream.py --p1-json`. | Ready / Contract Seeded |
| **D-03** | GitHub remote repo + Render account connection | External Platform | Blocks live public `/docs` URL & remote `RENDER_DEPLOY_HOOK_URL` trigger until connected. | Pending Push |
