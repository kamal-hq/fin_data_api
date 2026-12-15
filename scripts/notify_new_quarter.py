"""New-quarter notification script invoked by Project 5 (sec_13f_autopilot).

What it receives:
- GitHub owner/repo (--repo), quarter string (--quarter), optional PR URL and filing count.
- GITHUB_TOKEN env var (only when not using --dry-run).

What it returns:
- Sends a GitHub `repository_dispatch` event with `event_type: sec_13f_new_quarter`
  (or prints the exact JSON request payload in --dry-run mode).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from typing import Any

import httpx


EVENT_TYPE = "sec_13f_new_quarter"


def build_dispatch_payload(
    *,
    quarter: str,
    source_repo: str = "sec_13f_autopilot",
    pr_url: str | None = None,
    reconciled_funds: int | None = None,
) -> dict[str, Any]:
    client_payload: dict[str, Any] = {
        "quarter": quarter,
        "source_repo": source_repo,
        "notified_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    if pr_url:
        client_payload["pr_url"] = pr_url
    if reconciled_funds is not None:
        client_payload["reconciled_funds"] = reconciled_funds

    return {
        "event_type": EVENT_TYPE,
        "client_payload": client_payload,
    }


def send_repository_dispatch(
    *,
    repo: str,
    token: str,
    payload: dict[str, Any],
) -> int:
    url = f"https://api.github.com/repos/{repo}/dispatches"
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    with httpx.Client(timeout=15.0) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        return resp.status_code


def main() -> int:
    parser = argparse.ArgumentParser(description="Notify fin_data_api when Project 5 publishes a new 13F quarter.")
    parser.add_argument("--repo", default="OWNER/fin_data_api", help="GitHub repository slug owner/name.")
    parser.add_argument("--quarter", required=True, help="Filing quarter (e.g. 2025-Q4).")
    parser.add_argument("--pr-url", default=None, help="Optional validated Project 5 PR URL.")
    parser.add_argument("--reconciled-funds", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true", help="Print payload without making network calls.")
    args = parser.parse_args()

    payload = build_dispatch_payload(
        quarter=args.quarter,
        pr_url=args.pr_url,
        reconciled_funds=args.reconciled_funds,
    )
    if args.dry_run:
        print(json.dumps({"target_repo": args.repo, "payload": payload}, indent=2))
        return 0

    token = os.getenv("GITHUB_TOKEN", "").strip()
    if not token:
        print("Error: GITHUB_TOKEN environment variable is required unless --dry-run is set.", file=sys.stderr)
        return 1

    status_code = send_repository_dispatch(repo=args.repo, token=token, payload=payload)
    print(json.dumps({"dispatched": True, "status_code": status_code, "event_type": EVENT_TYPE}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
