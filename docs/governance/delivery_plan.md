# Delivery Plan & GitHub Projects Backlog (`fin_data_api`)

Tracking target: **GitHub Projects** (ADR-002), structured across 4 two-week/session milestones so work items, owners, and acceptance gates stay transparent.

---

## Milestone Roadmap
| Milestone | Target Phases | Exit Gate | Status |
| --- | --- | --- | --- |
| **M1: Foundation & Governance** | Phases 0–1 | ADRs locked; requirements, integration patterns, security note, and RAID log reviewed & committed. | Done |
| **M2: Core API & Security Controls** | Phases 2–3 | Upstream snapshot synced (`$0.00` delta); all 4 endpoints live; SHA-256 auth, rate limiter, CORS, & read-only DB verified. | Next |
| **M3: Cloud, CI/CD & BI Consumers** | Phases 4–5 | Non-root `Dockerfile`, `render.yaml`, CI + refresh workflows, P5 trigger script, and Power BI / Excel M-code ready. | Queued |
| **M4: Verification & Governance Closeout** | Phases 6–7 | Unit + OpenAPI contract tests green, local load test benchmarked, status report & lessons learned committed. | Queued |

---

## Sprint Backlog (GitHub Issues Template)
| Issue ID | Milestone | Title | Owner | Acceptance Criteria | Status |
| --- | --- | --- | --- | --- | --- |
| `API-01` | M1 | Lock free-tier cloud host (Render), tracker (GitHub Projects), DB store, BI consumers | Muhammad | ADRs recorded in `architecture_notes.md` & `context.md`. | Done |
| `API-02` | M1 | Author 1-page requirements, integration patterns, security note, and RAID log | Muhammad | Docs committed under `docs/governance/`. | Done |
| `API-03` | M2 | Build upstream sync script (`fin_report_pipeline` + 13F contract -> `api_snapshot.db`) | Engineering | Zero revenue delta vs P2 DB; metadata table populated. | Ready |
| `API-04` | M2 | Implement `/health`, `/v1/funds`, `/v1/signals`, `/v1/financials/{ticker}` + OpenAPI docs | Engineering | Strict Pydantic schemas, pagination, filters, allowlisted sort. | Ready |
| `API-05` | M2 | Implement SHA-256 key auth (`401`/`403`), sliding-window rate limit (`429`), CORS, zero-secret logs | Engineering | Missing/bad keys rejected; raw keys absent from logs. | Ready |
| `API-06` | M3 | Add non-root `Dockerfile`, `render.yaml`, CI test/build + deploy hook + `refresh_data.yml` | Engineering | CI green (`permissions: contents: read`); Render blueprint valid. | Ready |
| `API-07` | M3 | Create Power BI & Excel Power Query M scripts, Python `httpx` demo, and P5 dispatch script | Muhammad / Eng | Query parameter design avoids hardcoded keys; P5 `--dry-run` valid. | Ready |
| `API-08` | M4 | Write unit tests, OpenAPI contract tests, and execute local load benchmark (`p50`/`p95`) | Engineering | 100% pytest pass; latency measured & saved to `docs/load_test_report.md`. | Ready |
| `API-09` | M4 | Complete RAG Status Report, Lessons Learned, README, and Interview Kit | Muhammad | Measured metrics cited honestly; deploy follow-ups flagged. | Ready |
| `API-10` | Post-Repo | Push repo to GitHub, set `API_KEY_HASHES` & `RENDER_DEPLOY_HOOK_URL`, verify live Render URL & `.pbix` | Muhammad | Live `/docs` URL verified + Render cold start benchmarked. | Pending User Deploy |
