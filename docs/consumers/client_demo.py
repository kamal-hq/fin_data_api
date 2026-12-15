"""Executable Python consumer demo verifying health, 401 rejection, and /v1/* endpoints."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

import httpx


REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def _wait_for_health(
    client: httpx.Client,
    base_url: str,
    proc: subprocess.Popen[bytes] | None = None,
    timeout_s: float = 30.0,
) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if proc is not None and proc.poll() is not None:
            raise RuntimeError(f"Server exited early with code {proc.returncode}")
        try:
            resp = client.get(f"{base_url}/health")
            if resp.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Server did not become healthy at {base_url} within {timeout_s}s")


def run_consumer_checks(
    base_url: str,
    api_key: str,
    proc: subprocess.Popen[bytes] | None = None,
) -> dict[str, object]:
    with httpx.Client(timeout=15.0) as client:
        _wait_for_health(client, base_url, proc=proc)
        health = client.get(f"{base_url}/health")
        health.raise_for_status()

        unauth = client.get(f"{base_url}/v1/funds")
        if unauth.status_code != 401:
            raise AssertionError(f"Expected 401 for missing X-API-Key, got {unauth.status_code}")

        headers = {"X-API-Key": api_key}
        funds = client.get(f"{base_url}/v1/funds", params={"quarter": "2025-Q3", "limit": 5}, headers=headers)
        funds.raise_for_status()

        signals = client.get(
            f"{base_url}/v1/signals",
            params={"quarter": "2025-Q3", "cross_category_only": "true", "limit": 5},
            headers=headers,
        )
        signals.raise_for_status()

        ko = client.get(
            f"{base_url}/v1/financials/KO",
            params={"fiscal_year": 2026, "fiscal_quarter": 3, "limit": 1},
            headers=headers,
        )
        ko.raise_for_status()

        return {
            "health_status": health.json()["status"],
            "dataset_version": health.json()["dataset_version"],
            "unauth_funds_status": unauth.status_code,
            "funds_returned": funds.json()["pagination"]["returned"],
            "signals_returned": signals.json()["pagination"]["returned"],
            "ko_latest_period": ko.json()["items"][0]["period_key"],
            "ko_q3_2026_revenue_usd": ko.json()["items"][0]["revenue_usd"],
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify fin_data_api endpoints as a BI/Python consumer.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8018")
    parser.add_argument("--api-key", default=os.getenv("FIN_API_KEY", ""))
    parser.add_argument("--spawn-local", action="store_true")
    parser.add_argument("--port", type=int, default=8018)
    args = parser.parse_args()

    proc: subprocess.Popen[str] | None = None
    try:
        base_url = args.base_url.rstrip("/")
        api_key = args.api_key
        if args.spawn_local:
            api_key = f"demo_{secrets.token_urlsafe(16)}"
            digest = hashlib.sha256(api_key.encode("utf-8")).hexdigest()
            env = os.environ.copy()
            env["API_KEY_HASHES"] = digest
            env["APP_ENV"] = "consumer-demo"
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

        summary = run_consumer_checks(base_url, api_key, proc=proc)
        print(json.dumps(summary, indent=2))
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()
