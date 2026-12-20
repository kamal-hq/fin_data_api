# Walkthrough & Interview Kit (`fin_data_api`)

## 1. Two-Minute Spoken Explanation (For Interviews)
> *"In banking and finance teams, analysts often email exported spreadsheets of holdings and financial ratios back and forth, and within days those copies drift out of sync. In `fin_data_api`, I exposed the validated outputs from my earlier portfolio pipelines—company financials and TTM ratios from Project 2 (`fin_report_pipeline`), plus 13F institutional holdings and Smart Money Convergence signals matching Projects 1 & 5—through one secured, strictly read-only FastAPI service.*
>
> *From a design and security standpoint, every `/v1/*` endpoint enforces SHA-256 hashed API keys checked with constant-time `hmac.compare_digest` (failing closed if no key hashes are configured), a thread-safe sliding-window rate limiter returning `429` with `Retry-After`, explicit CORS allowlists, strict Pydantic schemas, read-only SQLite URI access (`?mode=ro`), and structured JSON access logs that record only an 8-character key hash prefix—never raw secrets.*
>
> *I also ran this project with consulting-style delivery governance: a 1-page requirements note, an enterprise bank DWH integration-patterns note covering REST vs. webhooks vs. batch transfers, a security threat model, a living RAID log, GitHub Actions CI with OpenAPI contract tests and `repository_dispatch` refresh hooks from Project 5, and ready-to-use Power BI / Excel Power Query M scripts. Upstream sync reconciles Project 2's 115 quarterly financial rows (`2021-Q1`–`2026-Q3`) with `$0.00` revenue discrepancy, all 20 unit and OpenAPI contract tests pass in CI alongside the Docker smoke build, and the service is live on Render Free Tier at `https://fin-data-api.onrender.com/docs`. Against the live cloud API, warm throughput measured `7.6 req/s` (`p50 = 448.26 ms`, `p95 = 1,239.42 ms`, `50/50` HTTP `200`), post-idle cold start after `~17 min` idle measured `25.57 s`, and Power BI Desktop refreshed live `KO` quarterly rows directly over HTTPS."*

---

## 2. Honest Engineering Failure / Debugging Story
- **What broke:** When writing the local concurrent HTTP load test harness (`tests/load/run_load_test.py --spawn-local`), sending 200 concurrent requests against a spawned Uvicorn server hung mid-run and raised `httpx.ReadTimeout`.
- **Root cause:** I had launched Uvicorn with `stdout=subprocess.PIPE` and `stderr=subprocess.PIPE` without asynchronously draining those pipes. Once our structured JSON access logs filled Windows' small pipe buffer, Uvicorn blocked synchronously trying to write logs while serving requests.
- **Fix & lesson:** Redirecting child stdout/stderr cleanly in the benchmark runner (paired with an explicit health-check poll loop) unblocked the server immediately, completing all `200/200` HTTP 200 requests at `82.9 req/s`.

---

## 3. High-Probability Interview Questions & Sharp Answers
1. **Why expose a read-only SQLite snapshot in a container instead of connecting FastAPI to a hosted Postgres instance?**
   - *Answer:* Financial 13F and quarterly XBRL marts update only once per quarter (plus restatements). Syncing reconciled outputs atomically into a `116 KB` read-only SQLite snapshot gives sub-millisecond reads, zero external managed-database limits or network hops on a free tier, and 100% deterministic CI/OpenAPI contract testing. If query volume or write frequency grew into intra-day multi-user workloads, the enterprise pattern in `docs/governance/integration_patterns.md` replaces SQLite cleanly with read-replicas of a bank Gold DWH.
2. **How do you prevent API keys from leaking in spreadsheets, logs, or Git?**
   - *Answer:* Three layers: (1) Server stores only SHA-256 digests (`API_KEY_HASHES`) and validates with `hmac.compare_digest`; (2) Structured JSON request middleware logs only an 8-character hash prefix (`key_id`) and never raw headers; (3) Power BI / Excel `.pq` scripts reference an `ApiKey` Power Query parameter rather than hardcoding secrets, backed by `.gitignore`, `.pre-commit-config.yaml` (`gitleaks`), and `tests/unit/test_security_hygiene.py`.
3. **Why combine REST pull endpoints with a `repository_dispatch` webhook from Project 5?**
   - *Answer:* Analysts pull slices on demand into Excel or Power BI via REST (`GET`), while upstream pipeline updates happen asynchronously when a filing lands. Using a webhook event (`sec_13f_new_quarter`) avoids wasteful polling while triggering automated CI validation and container refresh immediately when new verified data is published.

---

## 4. Resume Bullets (Strictly Using Measured Numbers)
- Built and documented a **read-only FastAPI financial data service** (`fin_data_api`) serving reconciled SEC XBRL quarterly financials (**115** quarters across **5** peers, `$0.00` upstream sync delta vs. warehouse) and 13F convergence signals to Power BI and Excel Power Query.
- Implemented **SHA-256 hashed API-key auth** (`hmac.compare_digest`, fail-closed `401`/`403`), sliding-window rate limiting (`429`), strict Pydantic/OpenAPI contracts, and read-only SQLite URI access, verified by **20/20 pytest unit, security-hygiene, and OpenAPI contract tests** (`test-and-contract` + Docker smoke build green in CI), **local load tests** (`82.9 req/s`, `p50=103.7 ms`, `p95=229.7 ms`), and **live Render Free Tier benchmarks** (`7.6 req/s`, `p50=448.26 ms`, `p95=1,239.42 ms`, `50/50` HTTP `200`; `25.57 s` cold start after `~17 min` idle).
- Authored enterprise delivery governance artifacts (**1-page requirements note, RAID log, threat model, DWH integration-patterns brief, GitHub Projects backlog, and RAG status report**) alongside Docker, Render Blueprint, and GitHub Actions CI + webhook refresh automation.
