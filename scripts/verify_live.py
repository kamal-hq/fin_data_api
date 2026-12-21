"""Read-only live deployment verification script for fin_data_api.

Checks performed (strictly GET / OPTIONS preflight — zero mutations):
1. GET /health returns HTTP 200 and status == "ok" (allows generous cold-start timeout).
2. GET /v1/funds without X-API-Key fails closed (401 or 403).
3. GET /v1/funds with X-API-Key (read from FIN_API_KEY env var; NEVER printed) returns 200.
4. OPTIONS /v1/funds CORS preflight from http://localhost:5173 returns NO Allow-Origin header.
5. Unauthenticated GET /v1/funds with spoofed CF-Connecting-IP is blocked (403 at Cloudflare edge, or 401/429).
6. Loop of unauthenticated GET /v1/funds requests with rotating spoofed X-Forwarded-For and
   True-Client-IP headers still triggers HTTP 429 on the real client IP.

Exits 0 only if all 6 checks pass; nonzero otherwise.
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Any

import httpx


def run_checks(
    client: httpx.Client,
    base_url: str,
    api_key: str,
    *,
    rate_limit_attempts: int = 15,
    cold_start_timeout: float = 90.0,
) -> tuple[bool, list[dict[str, Any]]]:
    base = base_url.rstrip("/")
    results: list[dict[str, Any]] = []

    def record(name: str, passed: bool, detail: str) -> None:
        results.append({"check": name, "passed": passed, "detail": detail})

    # 1. Health check (cold-start tolerant)
    try:
        r_health = client.get(f"{base}/health", timeout=cold_start_timeout)
        body = r_health.json() if r_health.headers.get("content-type", "").startswith("application/json") else {}
        ok = r_health.status_code == 200 and body.get("status") == "ok"
        record("health_200", ok, f"status={r_health.status_code}, payload_status={body.get('status')}")
    except Exception as exc:
        record("health_200", False, f"error={type(exc).__name__}")

    # 2. Unauthenticated /v1/funds fails closed
    try:
        r_unauth = client.get(f"{base}/v1/funds", timeout=30.0)
        ok = r_unauth.status_code in (401, 403)
        record("funds_unauth_rejected", ok, f"status={r_unauth.status_code}")
    except Exception as exc:
        record("funds_unauth_rejected", False, f"error={type(exc).__name__}")

    # 3. Authenticated /v1/funds succeeds (key NEVER printed)
    try:
        r_auth = client.get(
            f"{base}/v1/funds",
            params={"limit": 5},
            headers={"X-API-Key": api_key},
            timeout=30.0,
        )
        items_ok = False
        if r_auth.status_code == 200:
            items_ok = isinstance(r_auth.json().get("items"), list)
        record("funds_auth_200", r_auth.status_code == 200 and items_ok, f"status={r_auth.status_code}, items_list={items_ok}")
    except Exception as exc:
        record("funds_auth_200", False, f"error={type(exc).__name__}")

    # 4. CORS preflight from http://localhost:5173 returns NO Allow-Origin header
    try:
        r_cors = client.options(
            f"{base}/v1/funds",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "X-API-Key",
            },
            timeout=30.0,
        )
        acao = r_cors.headers.get("access-control-allow-origin")
        ok = acao is None
        record("cors_localhost_blocked", ok, f"status={r_cors.status_code}, allow_origin={acao!r}")
    except Exception as exc:
        record("cors_localhost_blocked", False, f"error={type(exc).__name__}")

    # 5. Spoofed CF-Connecting-IP is rejected at Cloudflare edge (403) or handled safely (401/429)
    try:
        r_cf = client.get(
            f"{base}/v1/funds",
            headers={"CF-Connecting-IP": "192.0.2.1"},
            timeout=30.0,
        )
        ok = r_cf.status_code in (401, 403, 429)
        record("cf_connecting_ip_spoof_rejected", ok, f"status={r_cf.status_code}")
    except Exception as exc:
        record("cf_connecting_ip_spoof_rejected", False, f"error={type(exc).__name__}")

    # 6. Rotating spoofed X-Forwarded-For + True-Client-IP must still hit HTTP 429
    statuses: list[int] = []
    hit_429 = False
    try:
        for i in range(1, rate_limit_attempts + 1):
            resp = client.get(
                f"{base}/v1/funds",
                headers={
                    "X-Forwarded-For": f"198.51.100.{(i % 250) + 1}",
                    "True-Client-IP": f"203.0.113.{(i % 250) + 1}",
                },
                timeout=30.0,
            )
            statuses.append(resp.status_code)
            if resp.status_code == 429:
                hit_429 = True
                break
        record(
            "spoofed_xff_true_client_ip_hit_429",
            hit_429,
            f"attempts={len(statuses)}, statuses={statuses[-5:] if len(statuses) > 5 else statuses}, hit_429={hit_429}",
        )
    except Exception as exc:
        record("spoofed_xff_true_client_ip_hit_429", False, f"error={type(exc).__name__}")

    all_passed = all(r["passed"] for r in results)
    return all_passed, results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only live security & health verification for fin_data_api."
    )
    parser.add_argument("url", help="Base URL of deployed API (e.g. https://fin-data-api.onrender.com)")
    parser.add_argument("--rate-limit-attempts", type=int, default=15)
    parser.add_argument("--cold-start-timeout", type=float, default=90.0)
    args = parser.parse_args(argv)

    api_key = os.getenv("FIN_API_KEY", "").strip()
    if not api_key:
        print("ERROR: FIN_API_KEY environment variable is required (never pass raw key as CLI arg).", file=sys.stderr)
        return 2

    with httpx.Client() as client:
        all_passed, results = run_checks(
            client,
            args.url,
            api_key,
            rate_limit_attempts=max(1, args.rate_limit_attempts),
            cold_start_timeout=max(1.0, args.cold_start_timeout),
        )

    for r in results:
        label = "PASS" if r["passed"] else "FAIL"
        print(f"[{label}] {r['check']}: {r['detail']}")

    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
