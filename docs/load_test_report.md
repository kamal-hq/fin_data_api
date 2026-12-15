# Load Test & Latency Benchmark Report (`fin_data_api`)

- **Measured At (UTC):** 2026-12-15T10:14:30Z
- **Target Environment:** Local Uvicorn (127.0.0.1, warm ASGI HTTP server)
- **Request Mix:** Equal rotation across `GET /health`, `GET /v1/funds`, `GET /v1/signals`, `GET /v1/financials/KO`
- **Total Requests:** 200 (Concurrency: 10)

## Measured Warm HTTP Performance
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

## Cloud Cold-Start Status
- **Live Render Cloud URL / Cold-Start Measurement:** *Pending user cloud deployment* (push repo to GitHub and deploy via `render.yaml`, then run `python tests/load/run_load_test.py --base-url <RENDER_URL> --api-key $env:FIN_API_KEY`). Based on Render Free Tier specs (15-min inactivity spin-down), expected cold-start latency on the first spun-down request is ~50–60s.
