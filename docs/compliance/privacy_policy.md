# Privacy Policy (`fin_data_api`)

- **Effective Date:** 2026-12-20
- **Operator & Contact:** Muhammad Kamal (`muhammad.kamal.hq@gmail.com`)
- **Service URL:** `https://fin-data-api.onrender.com`

*(Informational template tailored strictly to what this service actually processes; not legal advice.)*

## 1. Data Stored by the Service
This API stores **zero personal data**. Its read-only SQLite snapshot (`data/api_snapshot.db`) contains only:
- Public SEC EDGAR XBRL corporate financial statements and ratios (`KO`, `PEP`, `MDLZ`, `KDP`, `MNST`).
- **Sample contract fixture data** modeling institutional 13F fund summaries and convergence signals (`is_contract_fixture: true`) — **not real current institutional holdings**.

## 2. Transient Request Metadata Processed
When you send HTTP requests to the API:
- **Client IP address** (resolved via `True-Client-IP` / `CF-Connecting-IP` / right-most trusted `X-Forwarded-For` hop) is processed temporarily in RAM for rate limiting and failed-auth throttling (`60s` sliding window, bounded LRU dictionary) and emitted in JSON access logs.
- **API Key Hash Prefix (`key_id`):** Only the first 8 characters of the SHA-256 hash of a verified `X-API-Key` are logged. Raw API keys are never stored, logged, or accepted in URL query parameters.
- **No cookies, no user accounts, no analytics SDKs, no tracking pixels.**

## 3. Infrastructure Processor & Retention
- **Render** hosts the Docker container and retains ephemeral HTTP/runtime logs according to Render's Free Tier platform retention policy.
- **GitHub Actions** executes CI/CD workflows against public repository code and tests.
- No customer request data is sold, shared with advertisers, or persisted to any database.

## 4. Children's Data & Contact
This developer analytics API is not directed at children under 13 and does not knowingly collect personal information from children. Questions or log-related inquiries may be sent to `muhammad.kamal.hq@gmail.com`.
