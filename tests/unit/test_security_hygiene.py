"""Security hygiene tests: zero-secret logs, dry-run dispatch hook, and repo hygiene."""

from __future__ import annotations

import logging
import re

from fastapi.testclient import TestClient

from scripts.notify_new_quarter import build_dispatch_payload
from tests.conftest import REPO_ROOT, TEST_API_KEY


def test_access_logs_never_expose_raw_api_key(
    client: TestClient,
    auth_headers: dict[str, str],
    caplog,
) -> None:
    caplog.set_level(logging.INFO, logger="fin_data_api.access")
    resp = client.get("/v1/signals", params={"limit": 2}, headers=auth_headers)
    assert resp.status_code == 200

    combined_logs = "\n".join(record.getMessage() for record in caplog.records)
    assert TEST_API_KEY not in combined_logs
    assert '"path":"/v1/signals"' in combined_logs
    assert '"status_code":200' in combined_logs


def test_notify_new_quarter_payload_structure() -> None:
    payload = build_dispatch_payload(
        quarter="2025-Q4",
        pr_url="https://github.com/example/sec_13f_autopilot/pull/12",
        reconciled_funds=7,
    )
    assert payload["event_type"] == "sec_13f_new_quarter"
    assert payload["client_payload"]["quarter"] == "2025-Q4"
    assert payload["client_payload"]["source_repo"] == "sec_13f_autopilot"
    assert payload["client_payload"]["reconciled_funds"] == 7


def test_no_env_files_or_raw_keys_committed_in_repo() -> None:
    assert not (REPO_ROOT / ".env").exists()
    secret_pattern = re.compile(r"fda_[A-Za-z0-9_-]{20,}")

    for folder in (REPO_ROOT / "app", REPO_ROOT / "docs", REPO_ROOT / "scripts"):
        for file_path in folder.rglob("*"):
            if file_path.is_file() and file_path.suffix in {".py", ".md", ".pq", ".yaml", ".yml"}:
                content = file_path.read_text(encoding="utf-8")
                assert not secret_pattern.search(content), f"Potential raw API key in {file_path}"
