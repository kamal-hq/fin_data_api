# Licenses & Attribution (`fin_data_api`)

- **Contact:** Muhammad Kamal (`muhammad.kamal.hq@gmail.com`)
- **Effective Date:** 2026-12-20

## 1. Upstream Data Attribution
- **Company Financials (`/v1/financials/{ticker}`):** Derived from public regulatory filings via the **U.S. Securities and Exchange Commission (SEC) EDGAR `companyfacts` XBRL API** (`https://data.sec.gov`), which is public domain U.S. government data. Not endorsed by or affiliated with the SEC.
- **Institutional Funds & Signals (`/v1/funds`, `/v1/signals`):** **Sample contract fixture data** (`data/seed_13f_contract.json`, explicitly tagged `is_contract_fixture: true`) modeling the schema of institutional 13F filings for demonstration only — **not real holdings**.

## 2. Open-Source Software Dependencies
| Package | License | Role |
| --- | --- | --- |
| `fastapi` | MIT | Web framework & OpenAPI schema generation |
| `starlette` | BSD-3-Clause | ASGI toolkit & middleware |
| `uvicorn` | BSD-3-Clause | ASGI HTTP server |
| `pydantic` | MIT | Input/output schema validation |
| `httpx` | BSD-3-Clause | Async HTTP client for consumer demo & load testing |
| `pytest` | MIT | Automated test runner |
| `gitleaks` | MIT | Pre-commit secret scanning hook |
