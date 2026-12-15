# BI & Programmatic Consumer Guide (`fin_data_api`)

This guide shows how analysts consume the authenticated `fin_data_api` endpoints inside **Power BI Desktop**, **Microsoft Excel Power Query**, `curl`, and Python (`httpx`) — without committing API keys to files.

---

## 1. Security Setup Before Connecting
- Never hardcode a real `X-API-Key` inside a shared `.pbix`, `.xlsx`, `.pq`, or `.py` file.
- Store keys in **Power Query Parameters** (cleared before saving/sharing templates) or environment variables (`FIN_API_KEY`).
- Note the `Timeout = #duration(0, 0, 90, 0)` setting in both `.pq` scripts: on Render's Free Tier, a spun-down service can take **50–60 seconds** on the very first morning request before responding normally.

---

## 2. Option A — Power BI Desktop
1. Open Power BI Desktop -> **Home -> Transform Data -> Manage Parameters -> New Parameter**.
2. Create parameters:
   - `BaseUrl` (Type: `Text`, Value: `http://127.0.0.1:8000` locally or your Render URL)
   - `Ticker` (Type: `Text`, Value: `KO`)
   - `ApiKey` (Type: `Text`, Value: your generated `RAW_API_KEY`)
3. In Power Query Editor: **New Source -> Blank Query -> Advanced Editor**.
4. Paste [power_query_financials.pq](power_query_financials.pq) (or [power_query_signals.pq](power_query_signals.pq) with a `Quarter` parameter).
5. When Power BI prompts for authentication level on Web.Contents, choose **Anonymous** (because authentication is sent via the `X-API-Key` request header rather than Basic auth).
6. Click **Close & Apply**. Before committing or sharing a `.pbix` template, blank out `ApiKey`.

---

## 3. Option B — Microsoft Excel (Power Query `From Web`)
1. Open Excel -> **Data -> Get Data -> From Other Sources -> Blank Query**.
2. Create the same Parameters (`BaseUrl`, `Ticker` or `Quarter`, `ApiKey`) in **Home -> Manage Parameters**.
3. Open **Advanced Editor**, paste [power_query_financials.pq](power_query_financials.pq), select **Anonymous** privacy/credentials when prompted, and click **Close & Load** to land a refreshable Excel Table.
4. Click **Data -> Refresh All** whenever a new SEC quarter lands.

---

## 4. Option C — `curl` Verification Commands
```bash
# 1) Public health check (no key required)
curl -s http://127.0.0.1:8000/health

# 2) Verify unauthenticated rejection (expects HTTP 401)
curl -i http://127.0.0.1:8000/v1/funds

# 3) Authenticated query with header
curl -s -H "X-API-Key: $FIN_API_KEY" "http://127.0.0.1:8000/v1/financials/KO?limit=4"
```

---

## 5. Option D — Executable Python Consumer Verification (`client_demo.py`)
Run against a live deployed URL or spawn a temporary local verification server:
```bash
python docs/consumers/client_demo.py --spawn-local
```
