"""Concurrent HTTP load test benchmark for fin_data_api.

Supports either an external --base-url (e.g. deployed Render URL) OR --spawn-local
which launches Uvicorn cleanly in-process, warms up, measures latency, writes an
honest Markdown benchmark report, and stops Uvicorn on exit.
"""

from __future__ import annotations

import argparse
import asyncio
from collections import Counter
from datetime import datetime, timezone
import hashlib
import math
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

import httpx


REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def _percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        return 0.0
    idx = math.ceil((pct / 100.0) * len(sorted_values)) - 1
    idx = max(0, min(idx, len(sorted_values) - 1))
    return sorted_values[idx]


async def _wait_for_health(client: httpx.AsyncClient, base_url: str, timeout_s: float = 20.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            resp = await client.get(f"{base_url}/health")
            if resp.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        await asyncio.sleep(0.2)
    raise RuntimeError(f"Service did not become healthy at {base_url} within {timeout_s}s")


async def run_load_test(
    *,
    base_url: str,
    api_key: str,
    total_requests: int,
    concurrency: int,
) -> dict[str, object]:
    endpoints = [
        ("/health", False),
        ("/v1/funds?quarter=2025-Q3&limit=10", True),
        ("/v1/signals?quarter=2025-Q3&limit=10", True),
        ("/v1/financials/KO?limit=8", True),
    ]
    semaphore = asyncio.Semaphore(concurrency)
    headers = {"X-API-Key": api_key}

    latencies_ms: list[float] = []
    status_counts: Counter[int] = Counter()

    async with httpx.AsyncClient(timeout=30.0) as client:
        await _wait_for_health(client, base_url)
        # Warm-up 1 call per endpoint so steady-state p50/p95 reflects warm serving
        for path, needs_auth in endpoints:
            await client.get(f"{base_url}{path}", headers=headers if needs_auth else None)

        async def _worker(idx: int) -> None:
            path, needs_auth = endpoints[idx % len(endpoints)]
            async with semaphore:
                t0 = time.perf_counter()
                resp = await client.get(
                    f"{base_url}{path}",
                    headers=headers if needs_auth else None,
                )
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                latencies_ms.append(elapsed_ms)
                status_counts[resp.status_code] += 1

        t_start = time.perf_counter()
        await asyncio.gather(*(_worker(i) for i in range(total_requests)))
        total_elapsed_s = time.perf_counter() - t_start

    sorted_lat = sorted(latencies_ms)
    return {
        "measured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "target_url": base_url,
        "total_requests": total_requests,
        "concurrency": concurrency,
        "total_elapsed_s": round(total_elapsed_s, 3),
        "rps": round(total_requests / total_elapsed_s, 1) if total_elapsed_s > 0 else 0.0,
        "min_ms": round(sorted_lat[0], 2) if sorted_lat else 0.0,
        "p50_ms": round(_percentile(sorted_lat, 50), 2),
        "p95_ms": round(_percentile(sorted_lat, 95), 2),
        "p99_ms": round(_percentile(sorted_lat, 99), 2),
        "max_ms": round(sorted_lat[-1], 2) if sorted_lat else 0.0,
        "status_codes": dict(sorted(status_counts.items())),
    }


def _format_markdown_report(result: dict[str, object], local_mode: bool) -> str:
    env_label = "Local Uvicorn (127.0.0.1, warm ASGI HTTP server)" if local_mode else str(result["target_url"])
    return (
        "# Load Test & Latency Benchmark Report (`fin_data_api`)\n\n"
        f"- **Measured At (UTC):** {result['measured_at_utc']}\n"
        f"- **Target Environment:** {env_label}\n"
        f"- **Request Mix:** Equal rotation across `GET /health`, `GET /v1/funds`, `GET /v1/signals`, `GET /v1/financials/KO`\n"
        f"- **Total Requests:** {result['total_requests']} (Concurrency: {result['concurrency']})\n\n"
        "## Measured Warm HTTP Performance\n"
        "| Metric | Value |\n"
        "| --- | --- |\n"
        f"| Total Elapsed Time | {result['total_elapsed_s']} s |\n"
        f"| Throughput | {result['rps']} req/s |\n"
        f"| Min Latency | {result['min_ms']} ms |\n"
        f"| **p50 Latency** | **{result['p50_ms']} ms** |\n"
        f"| **p95 Latency** | **{result['p95_ms']} ms** |\n"
        f"| p99 Latency | {result['p99_ms']} ms |\n"
        f"| Max Latency | {result['max_ms']} ms |\n"
        f"| HTTP Status Counts | `{result['status_codes']}` |\n\n"
        "## Cloud Cold-Start Status\n"
        "- **Live Render Cloud URL / Cold-Start Measurement:** *Pending user cloud deployment* (push repo to GitHub and deploy via `render.yaml`, then run `python tests/load/run_load_test.py --base-url <RENDER_URL> --api-key $env:FIN_API_KEY`). Based on Render Free Tier specs (15-min inactivity spin-down), expected cold-start latency on the first spun-down request is ~50–60s.\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run concurrent latency benchmark against fin_data_api.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8019")
    parser.add_argument("--api-key", default=os.getenv("FIN_API_KEY", ""))
    parser.add_argument("--requests", type=int, default=200)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--spawn-local", action="store_true")
    parser.add_argument("--port", type=int, default=8019)
    parser.add_argument("--write-report", type=Path, default=None)
    args = parser.parse_args()

    proc: subprocess.Popen[str] | None = None
    try:
        base_url = args.base_url.rstrip("/")
        api_key = args.api_key
        if args.spawn_local:
            api_key = f"load_{secrets.token_urlsafe(16)}"
            digest = hashlib.sha256(api_key.encode("utf-8")).hexdigest()
            env = os.environ.copy()
            env["API_KEY_HASHES"] = digest
            env["RATE_LIMIT_REQUESTS"] = "10000"
            env["RATE_LIMIT_WINDOW_SECONDS"] = "60"
            env["APP_ENV"] = "local-benchmark"
            base_url = f"http://127.0.0.1:{args.port}"
            proc = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "app.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(args.port),
                    "--log-level",
                    "warning",
                    "--no-access-log",
                ],
                cwd=str(REPO_ROOT),
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        result = asyncio.run(
            run_load_test(
                base_url=base_url,
                api_key=api_key,
                total_requests=args.requests,
                concurrency=args.concurrency,
            )
        )
        print(result)
        if args.write_report is not None:
            args.write_report.parent.mkdir(parents=True, exist_ok=True)
            args.write_report.write_text(
                _format_markdown_report(result, local_mode=args.spawn_local),
                encoding="utf-8",
            )
            print(f"Wrote load test report to {args.write_report}")
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()
