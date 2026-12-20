# Security & Compliance Audit Report (`fin_data_api`)

- **Audit Date:** 2026-12-20
- **Repository:** `fin_data_api` (branch: `security-compliance-audit`, base `main`: `0694b64`)
- **Contact:** Muhammad Kamal (`muhammad.kamal.hq@gmail.com`)
- **Overall Risk Rating:** **LOW** (after hardening applied on this branch; live `render.yaml` CORS tightening awaits explicit approval)

## 1. Executive Summary — Top 5 Actions You Must Do Now
1. **Review & merge `security-compliance-audit` → `main`:** Brings hardened rate limiting (Render proxy-safe IP extraction, verified `key_id` buckets, failed-auth throttling), HSTS/Permissions-Policy headers, offset cap, safe error handlers, SHA-pinned CI actions, `.env.example`, and compliance docs live.
2. **Approve CORS decision (`render.yaml`, `NEEDS APPROVAL`):** Currently **no browser frontend** calls this API (only Power BI Desktop, Excel Power Query, `curl`, Python `httpx`, and Swagger `/docs` same-origin). Recommend removing `localhost` origins from `render.yaml` (`CORS_ALLOWED_ORIGINS: ""` on production) — NOT edited here because Render auto-deploys from `main`.
3. **Verify `GITHUB_TOKEN` is NOT set on Render:** Confirmed absent from `app/` and `render.yaml` (used exclusively by CLI `scripts/notify_new_quarter.py`). Confirm once inside the Render dashboard Env tab.
4. **Rotate keys periodically using the enhanced CLI:** `python scripts/generate_api_key.py --rotate-existing "$OLD_API_KEY_HASH"` produces zero-downtime comma-separated `API_KEY_HASHES`.
5. **Confirm 13F fixture label meets portfolio needs:** `/v1/funds` and `/v1/signals` are explicitly labeled as **sample contract fixtures, not real holdings**, across `/docs`, `README.md`, and `docs/compliance/`.

## 2. Feature Map & Audit Phases
| Phase | Status | Reason / Evidence |
| --- | --- | --- |
| Phase 0 — Recon | **Ran** | Read-only FastAPI + bundled `data/api_snapshot.db` (`6` tables, `?mode=ro`). No login, no browser UI, no uploads, no payments, no cookies/analytics. |
| Phase 1 — Secrets & Env Vars | **Ran** | Full git history scan: `0` forbidden files, `0` secret hits, `0` leaked emails. Added `.env.example` (`.gitignore` updated with `!.env.example`) and enhanced entropy/rotation in `scripts/generate_api_key.py`. |
| Phase 2 — Auth & Sessions | **Skipped** | User login/OAuth/cookies not present. Server-to-client `X-API-Key` header checked in `app/auth.py` (SHA-256 + constant-time `hmac.compare_digest`, fail-closed, never accepted in URLs). |
| Phase 3 — Database (SQLite) | **Ran (molded)** | Own bundled read-only SQLite snapshot (`?mode=ro`, container `chmod 444`). All query values parameterized; sort columns allowlisted; sync script table/column names now allowlisted (`scripts/sync_upstream.py`). Supabase/RLS not present. |
| Phase 4 — AppSec & CI | **Ran** | Hardened `app/rate_limit.py`, `app/logging_utils.py`, `app/main.py`, router `offset <= 10000`, safe `503`/`500` handlers, HSTS + `Permissions-Policy`, SHA-pinned GitHub Actions (`permissions: contents: read`). `pip-audit` is not installed offline; `requirements.txt` uses current Python 3.12 packages (`fastapi 0.168.1`, `starlette 1.10.0`, `pydantic 2.13.4`, `httpx 0.28.1`). |
| Phase 5 — Compliance Docs | **Ran (API-molded)** | Added `docs/compliance/privacy_policy.md`, `terms_of_service.md`, `licenses_and_attribution.md`, linked from `README.md` and FastAPI `/docs` description. Cookie notice, data deletion flow, and OAuth consent screen skipped (not present). |
| Phase 6 — Verify | **Ran** | `pytest -v`: **27/27 passed** (`0.70s`), plus fresh-clone verification. |

## 3. Findings Table
| ID | Severity | Location | Issue | Status | How to Verify |
| --- | --- | --- | --- | --- | --- |
| `API-SEC-01` | High | `app/rate_limit.py:64-73` | Unverified `X-API-Key` values created separate buckets and left-most `X-Forwarded-For` was trusted, allowing brute-force/rate-limit bypass. | **Fixed** | `test_spoofed_leftmost_xff_cannot_bypass_rate_limit`, `test_true_client_ip_overrides_forged_xff`, `test_rotating_invalid_api_keys_hit_auth_fail_throttle` |
| `API-SEC-02` | Medium | `app/rate_limit.py:26-62` | In-memory `_buckets` dictionary lacked expiry pruning and max-size cap (RAM exhaustion risk on 512 MB Render). | **Fixed** | `test_rate_limiter_enforces_max_buckets_and_expiry` |
| `API-SEC-03` | Medium | `app/logging_utils.py:72-76` | Missing `Strict-Transport-Security` (HTTPS/prod) and `Permissions-Policy`. | **Fixed** | `test_security_headers_including_hsts_in_production` |
| `API-SEC-04` | Medium | `app/main.py` | Missing global exception handlers for `FileNotFoundError` / unhandled errors (risk of leaking paths/tracebacks). | **Fixed** | Reviewed `app/main.py` handlers (`503` / `500` generic JSON) |
| `API-SEC-05` | Low | `app/routers/*.py` | `offset` had no upper bound (`ge=0` only). | **Fixed** | `test_offset_upper_bound_rejected` (`offset=10001` → `422`) |
| `API-SEC-06` | Low | `.github/workflows/*.yml` | Actions pinned to mutable major tags (`@v4`, `@v5`) instead of commit SHAs. | **Fixed** | Inspect `.github/workflows/ci.yml` & `refresh_data.yml` |
| `API-SEC-07` | Low | `scripts/sync_upstream.py:222` | Dynamic table/column interpolation lacked explicit allowlist assertion. | **Fixed** | `ALLOWED_SRC_TABLES`, `ALLOWED_DST_TABLES`, `ALLOWED_SYNC_COLUMNS` |
| `API-SEC-08` | Low | `render.yaml:18` | `CORS_ALLOWED_ORIGINS` lists `localhost:3000,localhost:8000` in production even though **zero browser apps** call this API. | **Needs approval** | Untouched (`render.yaml` triggers Render auto-deploy on `main`). Approve setting `CORS_ALLOWED_ORIGINS: ""` in Render dashboard or `render.yaml`. |
| `API-SEC-09` | Info | `app/main.py` (`/docs`) | Keep `/docs` **public**? | **Documented (No change)** | Yes — Swagger UI is the public portfolio demo; it exposes schema only and `/v1/*` fails closed (`401`/`403`) without a valid key. |
| `API-SEC-10` | Info | `scripts/notify_new_quarter.py` | Confirm `GITHUB_TOKEN` scope & absence from Render/app. | **Fixed (Test added)** | `test_github_token_not_in_app_or_render_and_no_raw_keys_committed` |

## 4. Commits Made (`security-compliance-audit`)
1. `chore(security): add .env.example, key rotation CLI, and SHA-pinned GitHub Actions`
2. `chore(security): track .env.example template via .gitignore negation`
3. `fix(security): harden rate limiter, proxy IP extraction, headers, and safe error handlers`
4. `fix(security): cap pagination offset, allowlist sync SQL, and add hardening tests`
5. `docs(compliance): add privacy policy, terms, attribution, and SECURITY_AUDIT.md`

## 5. Manual Actions for Owner (Dashboard Changes)
1. **Render → `fin-data-api` → Environment:** Verify `GITHUB_TOKEN` is absent; optionally set `CORS_ALLOWED_ORIGINS` to empty string (no cross-origin browsers call this API) and review `TRUSTED_PROXY_HOPS=1` / `AUTH_FAIL_RATE_LIMIT_REQUESTS=10`.
2. **GitHub → Repo Settings → Security:** Confirm Dependabot alerts and Secret Scanning are enabled on `kamal-hq/fin_data_api`.
3. **Local workstation:** Install/run `pre-commit install` so the `gitleaks` hook runs automatically on future commits.

## 6. Shared-Database Notes
Not applicable — `data/api_snapshot.db` is owned solely by `fin_data_api`.

## 7. Items Deliberately Not Changed (Risk to Existing Behavior)
- **`render.yaml`:** Untouched because Render auto-deploys from `main`. CORS tightening is documented as `NEEDS APPROVAL` (`API-SEC-08`); `app/config.py` now cleanly supports `CORS_ALLOWED_ORIGINS=""` via env override whenever approved.
- **Public `/docs` route:** Left public intentionally as the live portfolio OpenAPI UI while `/v1/*` stays strictly authenticated (`API-SEC-09`).
- **CSP header on API:** Deliberately not added globally because FastAPI's built-in Swagger `/docs` and `/redoc` load CDN scripts/styles and an uncalibrated CSP would break `/docs`; JSON API responses already carry `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, `Cache-Control: no-store`, and `HSTS`.

## 8. Remaining Risks & 30-Day Follow-Up
- Run `pip-audit` once online (or add a scheduled GitHub Actions `pip-audit` job) to monitor CVE advisories continuously.
- Review Render edge `True-Client-IP` / `X-Forwarded-For` logs once deployed from `security-compliance-audit` to confirm `TRUSTED_PROXY_HOPS=1` matches live Render traffic.
- Bump pinned GitHub Action SHAs periodically (e.g., Node.js 24 native `actions/checkout` / `actions/setup-python` releases).
