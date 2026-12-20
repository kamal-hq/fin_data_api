# Load Test & Latency Benchmark Report (`fin_data_api`)

## 1. Local Uvicorn Baseline (Warm ASGI HTTP Server)
- **Measured At (UTC):** 2026-12-15T10:14:30Z
- **Target Environment:** Local Uvicorn (`127.0.0.1`)
- **Request Mix:** Equal rotation across `GET /health`, `GET /v1/funds`, `GET /v1/signals`, `GET /v1/financials/KO`
- **Total Requests:** 200 (Concurrency: 10)

| Metric | Value |
| --- | --- |
| Total Elapsed Time | 2.413 s |
| Throughput | 82.9 req/s |
| Min Latency | 35.6 ms |
| **p50 Latency** | **103.73 ms** |
| **p95 Latency** | **229.73 ms** |
| p99 Latency | 246.29 ms |
| Max Latency | 254.34 ms |
| HTTP Status Counts | `{200: 200}` |

## 2. Live Render Cloud Benchmark (Free Tier, Warm)
- **Measured At (UTC):** 2026-12-20T16:13:24Z
- **Target URL:** `https://fin-data-api.onrender.com`
- **Request Mix:** Equal rotation across `GET /health`, `GET /v1/funds`, `GET /v1/signals`, `GET /v1/financials/KO`
- **Total Requests:** 50 (Concurrency: 5 — sized under the 60 req / 60s rate limit)

| Metric | Value |
| --- | --- |
| Total Elapsed Time | 6.618 s |
| Throughput | 7.6 req/s |
| Min Latency | 304.53 ms |
| **p50 Latency** | **448.26 ms** |
| **p95 Latency** | **1,239.42 ms** |
| p99 Latency | 2,347.23 ms |
| Max Latency | 2,347.23 ms |
| HTTP Status Counts | `{200: 50}` |

## 3. Cloud Cold-Start Measurement (Free Tier, Post-Idle)
- **Measured At (UTC):** 2026-12-20T16:45Z (after `~17 min` idle)
- **Endpoint:** `GET https://fin-data-api.onrender.com/health`
- **Measured Cold-Start Latency:** **`25.57 s`** (`25.566 s`)
