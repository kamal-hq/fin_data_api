# Terms of Service (`fin_data_api`)

- **Effective Date:** 2026-12-20
- **Operator & Contact:** Muhammad Kamal (`muhammad.kamal.hq@gmail.com`)

*(Template for portfolio/informational API use; not legal advice.)*

## 1. Nature of Service & Sample Data Notice
`fin_data_api` is a strictly **read-only (`GET`-only) portfolio demonstration API** serving:
- Normalized historical SEC EDGAR XBRL financial data (`KO`, `PEP`, `MDLZ`, `KDP`, `MNST`).
- **Sample 13F contract fixture records** (`GET /v1/funds`, `GET /v1/signals`, marked `is_contract_fixture: true`). These records are **sample data for schema demonstration, not real or complete institutional holdings**.

## 2. Not Investment Advice
Nothing served by this API, its documentation, or connected Power Query templates constitutes investment, financial, legal, tax, or accounting advice, nor a recommendation to buy, sell, or hold any security.

## 3. No Warranty ("As-Is") & Data Accuracy
The service is provided **"as-is" and "as-available"** without warranties of any kind. Financial data may be **delayed, restated, incomplete, or inaccurate**. Do not rely on this API for trading, regulatory reporting, or production financial decisions; always verify against official SEC filings at `sec.gov`.

## 4. Acceptable Use & Rate Limits
- Authenticate solely with an assigned `X-API-Key` header; do not attempt to bypass authentication, spoof proxy headers, or circumvent rate limits.
- Excessive requests receive HTTP `429 Too Many Requests` (`60` req / `60s` default; `10` failed auth attempts / `60s`).
- Render Free Tier sleeps after 15 minutes of inactivity (measured post-idle cold start: `25.57 s`).

## 5. Limitation of Liability
To the maximum extent permitted by applicable law, the operator shall not be liable for any direct, indirect, incidental, or consequential damages arising from use of, or inability to use, this API or its outputs. Contact: `muhammad.kamal.hq@gmail.com`.
