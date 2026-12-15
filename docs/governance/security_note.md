# Security Architecture & Threat Model Note (`fin_data_api`)

## 1. Security Posture Summary
`fin_data_api` is a strictly **read-only (`GET`-only)** analytics API handling public institutional filings (13F) and public company financial statements (SEC XBRL). Even though the underlying data is public, enterprise APIs still require strict authentication, abuse prevention, input sanitization, and zero-secret hygiene to protect availability, auditability, and consumer trust.

---

## 2. Threat Model & Implemented Controls

| Threat / Risk | Control Implemented | Code / Config Location |
| --- | --- | --- |
| **Unauthenticated scraping or quota exhaustion** | Mandatory `X-API-Key` header on every `/v1/*` route (`401` if missing, `403` if invalid). | `app/auth.py` |
| **Secret leakage from code, repo, or DB** | Plaintext keys are **never** stored anywhere. Only lowercase 64-char SHA-256 hex digests live in `API_KEY_HASHES` env var. `.gitignore` blocks `.env*`/`*.key`; `.pre-commit-config.yaml` enforces `gitleaks`. | `app/auth.py`, `app/config.py`, `.gitignore`, `.pre-commit-config.yaml` |
| **Fail-open misconfiguration** | If `API_KEY_HASHES` is unset or empty, `require_api_key` evaluates all hashes (none) and fails closed with `403 Invalid API key`. | `app/auth.py` |
| **Timing side-channel on key check** | Keys are compared after SHA-256 hashing using constant-time `hmac.compare_digest` iterating across all configured hashes without short-circuiting. | `app/auth.py` |
| **Brute force / burst DoS on free tier** | Thread-safe in-memory `SlidingWindowRateLimiter` (default `60` req / `60s` per key prefix or client IP) returns HTTP `429` with `Retry-After` and `X-RateLimit-*` headers. | `app/rate_limit.py` |
| **SQL injection via sort/filter params** | All SQL filters use parameterized `?` bindings; all `sort_by` and `sort_dir` values map through explicit strict `dict` allowlists + Pydantic `Literal` enums. | `app/db.py`, `app/routers/*.py` |
| **Unexpected mutations / SQLite tampering** | Zero `POST`/`PUT`/`PATCH`/`DELETE` routes in FastAPI (`405`). Snapshot DB is opened with SQLite URI `?mode=ro` and containerized with `chmod 444`. | `app/db.py`, `Dockerfile` |
| **Credential leakage in logs** | JSON request logger records only `request_id`, `method`, `path`, `status_code`, `duration_ms`, and an 8-char hash prefix (`key_id`). `X-API-Key`, `Authorization`, and `Cookie` headers are never logged. | `app/logging_utils.py` |
| **Cross-site browser abuse & MIME sniffing** | Explicit `CORS_ALLOWED_ORIGINS` allowlist (`GET` only, `allow_credentials=False`) plus `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`. | `app/main.py` |
| **Over-privileged CI/CD & container root** | GitHub Actions workflows pin `permissions: contents: read`. Dockerfile runs under non-root `appuser` (UID `1000`). | `.github/workflows/*.yml`, `Dockerfile` |

---

## 3. Key Management Runbook
1. Generate a key pair locally (never commit the raw key):
   ```bash
   python scripts/generate_api_key.py
   ```
2. Put **only** the `SHA256_HASH` into Render's Environment Variable `API_KEY_HASHES` (comma-separated for zero-downtime key rotation).
3. Distribute the raw key strictly out-of-band to authorized BI consumers (entered locally inside Power BI / Excel Data Source settings or terminal env var — never pasted into `.pq` scripts committed to Git).
4. To rotate keys: append the new SHA-256 hash to `API_KEY_HASHES`, update consumer configs, then remove the old hash.
