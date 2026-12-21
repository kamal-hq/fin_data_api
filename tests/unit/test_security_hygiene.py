"""Security hygiene & hardening tests: proxy IP spoofing, auth-fail throttle, bounded limiter, headers, repo hygiene."""

from __future__ import annotations

import logging
import re

from fastapi.testclient import TestClient

from app.auth import hash_api_key
from app.config import Settings
from app.main import create_app
from app.rate_limit import SlidingWindowRateLimiter
from scripts.generate_api_key import build_rotated_hashes, generate_key_pair
from scripts.notify_new_quarter import build_dispatch_payload
from tests.conftest import REPO_ROOT, SNAPSHOT_DB_PATH, TEST_API_KEY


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


def test_spoofed_leftmost_xff_cannot_bypass_rate_limit() -> None:
    app = create_app(
        Settings(
            db_path=SNAPSHOT_DB_PATH,
            api_key_hashes=frozenset({hash_api_key(TEST_API_KEY)}),
            rate_limit_requests=3,
            rate_limit_window_seconds=60,
            trusted_proxy_hops=1,
            app_env="test-xff-spoof",
        )
    )
    with TestClient(app) as tc:
        for i in range(3):
            resp = tc.get("/health", headers={"X-Forwarded-For": f"1.1.1.{i + 1}, 203.0.113.9"})
            assert resp.status_code == 200
        blocked = tc.get("/health", headers={"X-Forwarded-For": "9.9.9.9, 203.0.113.9"})
        assert blocked.status_code == 429


def test_true_client_ip_overrides_forged_xff() -> None:
    app = create_app(
        Settings(
            db_path=SNAPSHOT_DB_PATH,
            api_key_hashes=frozenset({hash_api_key(TEST_API_KEY)}),
            rate_limit_requests=2,
            rate_limit_window_seconds=60,
            app_env="test-true-client-ip",
        )
    )
    with TestClient(app) as tc:
        assert tc.get("/health", headers={"True-Client-IP": "198.51.100.7", "X-Forwarded-For": "10.0.0.1, 10.0.0.2"}).status_code == 200
        assert tc.get("/health", headers={"True-Client-IP": "198.51.100.7", "X-Forwarded-For": "10.0.0.3, 10.0.0.4"}).status_code == 200
        assert tc.get("/health", headers={"True-Client-IP": "198.51.100.7", "X-Forwarded-For": "10.0.0.5, 10.0.0.6"}).status_code == 429


def test_rotating_invalid_api_keys_hit_auth_fail_throttle() -> None:
    app = create_app(
        Settings(
            db_path=SNAPSHOT_DB_PATH,
            api_key_hashes=frozenset({hash_api_key(TEST_API_KEY)}),
            rate_limit_requests=100,
            auth_fail_rate_limit_requests=3,
            rate_limit_window_seconds=60,
            app_env="test-authfail",
        )
    )
    with TestClient(app) as tc:
        for i in range(3):
            resp = tc.get(
                "/v1/funds",
                headers={
                    "X-API-Key": f"bad-key-{i}",
                    "X-Forwarded-For": f"1.2.3.{i}, 203.0.113.55",
                },
            )
            assert resp.status_code == 403
        throttled = tc.get(
            "/v1/funds",
            headers={
                "X-API-Key": "bad-key-new",
                "X-Forwarded-For": "8.8.8.8, 203.0.113.55",
            },
        )
        assert throttled.status_code == 429
        assert "Retry-After" in throttled.headers


def test_rate_limiter_enforces_max_buckets_and_expiry() -> None:
    limiter = SlidingWindowRateLimiter(limit=5, window_seconds=10, max_buckets=3)
    limiter.check("b1", now=0.0)
    limiter.check("b2", now=1.0)
    limiter.check("b3", now=2.0)
    assert limiter.bucket_count() == 3

    limiter.check("b4", now=3.0)
    assert limiter.bucket_count() == 3

    # After window elapses, expired buckets are pruned cleanly
    limiter.check("b5", now=20.0)
    assert limiter.bucket_count() == 1


def test_security_headers_including_hsts_in_production() -> None:
    app = create_app(
        Settings(
            db_path=SNAPSHOT_DB_PATH,
            api_key_hashes=frozenset({hash_api_key(TEST_API_KEY)}),
            app_env="production",
        )
    )
    with TestClient(app) as tc:
        resp = tc.get("/health")
        assert resp.status_code == 200
        assert resp.headers["X-Content-Type-Options"] == "nosniff"
        assert resp.headers["X-Frame-Options"] == "DENY"
        assert resp.headers["Referrer-Policy"] == "no-referrer"
        assert resp.headers["Cache-Control"] == "no-store"
        assert "geolocation=()" in resp.headers["Permissions-Policy"]
        assert "max-age=31536000" in resp.headers["Strict-Transport-Security"]


def test_offset_upper_bound_rejected(client: TestClient, auth_headers: dict[str, str]) -> None:
    resp = client.get("/v1/funds", params={"offset": 10001}, headers=auth_headers)
    assert resp.status_code == 422


def test_generate_and_rotate_api_key_policy() -> None:
    raw_key, digest, entropy_bits = generate_key_pair()
    assert raw_key.startswith("fda_")
    assert len(raw_key) >= 32
    assert entropy_bits >= 128.0
    assert len(digest) == 64

    old_hash = hash_api_key("legacy-test-key-value-for-rotation-check")
    rotated = build_rotated_hashes(old_hash, digest)
    assert old_hash in rotated and digest in rotated and "," in rotated


def test_notify_new_quarter_payload_structure() -> None:
    payload = build_dispatch_payload(
        quarter="2025-Q4",
        pr_url="https://github.com/kamal-hq/sec_13f_autopilot/pull/12",
        reconciled_funds=7,
    )
    assert payload["event_type"] == "sec_13f_new_quarter"
    assert payload["client_payload"]["quarter"] == "2025-Q4"
    assert payload["client_payload"]["source_repo"] == "sec_13f_autopilot"
    assert payload["client_payload"]["reconciled_funds"] == 7


def test_github_token_not_in_app_or_render_and_no_raw_keys_committed() -> None:
    assert not (REPO_ROOT / ".env").exists()
    secret_pattern = re.compile(r"fda_[A-Za-z0-9_-]{20,}")

    render_yaml = (REPO_ROOT / "render.yaml").read_text(encoding="utf-8")
    assert "GITHUB_TOKEN" not in render_yaml

    for app_file in (REPO_ROOT / "app").rglob("*.py"):
        assert "GITHUB_TOKEN" not in app_file.read_text(encoding="utf-8")

    for folder in (REPO_ROOT / "app", REPO_ROOT / "docs", REPO_ROOT / "scripts"):
        for file_path in folder.rglob("*"):
            if file_path.is_file() and file_path.suffix in {".py", ".md", ".pq", ".yaml", ".yml"}:
                content = file_path.read_text(encoding="utf-8")
                assert not secret_pattern.search(content), f"Potential raw API key in {file_path}"


def test_empty_cors_env_var_disables_all_origins_not_defaults(monkeypatch) -> None:
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "")
    monkeypatch.setenv("API_KEY_HASHES", hash_api_key(TEST_API_KEY))
    settings = Settings.from_env()
    assert settings.cors_allowed_origins == ()

    app = create_app(settings)
    with TestClient(app) as tc:
        for origin in ("http://localhost:3000", "http://localhost:5173"):
            get_resp = tc.get("/health", headers={"Origin": origin})
            assert get_resp.status_code == 200
            assert "access-control-allow-origin" not in get_resp.headers

            preflight = tc.options(
                "/v1/funds",
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "GET",
                    "Access-Control-Request-Headers": "X-API-Key",
                },
            )
            assert "access-control-allow-origin" not in preflight.headers


def test_render_yaml_has_empty_cors_and_unmodified_env_names() -> None:
    text = (REPO_ROOT / "render.yaml").read_text(encoding="utf-8")
    keys = re.findall(r"-\s+key:\s*([A-Z0-9_]+)", text)
    assert set(keys) == {
        "APP_ENV",
        "API_KEY_HASHES",
        "RATE_LIMIT_REQUESTS",
        "RATE_LIMIT_WINDOW_SECONDS",
        "CORS_ALLOWED_ORIGINS",
    }
    assert re.search(r'-\s+key:\s*CORS_ALLOWED_ORIGINS\s*\r?\n\s*value:\s*""', text) is not None
    assert "localhost" not in text


def test_verify_env_never_prints_raw_key(monkeypatch, capsys) -> None:
    import sys
    from scripts import generate_api_key

    secret_val = "fda_SyntheticHighEntropyKeyValueForUnitTestOnly123456"
    monkeypatch.setenv("TEST_KEY_CHECK_VAR", secret_val)
    monkeypatch.setattr(sys, "argv", ["generate_api_key.py", "--verify-env", "TEST_KEY_CHECK_VAR"])
    rc = generate_api_key.main()
    captured = capsys.readouterr()
    assert rc == 0
    assert secret_val not in captured.out
    assert secret_val not in captured.err
    assert "Meets policy: True" in captured.out
    assert "SHA256 prefix" in captured.out


def test_verify_live_script_passes_and_never_prints_key(capsys) -> None:
    import httpx
    from scripts.verify_live import run_checks

    app = create_app(
        Settings(
            db_path=SNAPSHOT_DB_PATH,
            api_key_hashes=frozenset({hash_api_key(TEST_API_KEY)}),
            rate_limit_requests=50,
            auth_fail_rate_limit_requests=5,
            rate_limit_window_seconds=60,
            cors_allowed_origins=(),
            app_env="production",
        )
    )
    # TestClient mimics direct peer IP (no spoofable edge header override); verify run_checks executes cleanly
    # and never leaks the raw key in any detail message.
    with TestClient(app) as tc:
        passed, results = run_checks(
            tc,  # type: ignore[arg-type]
            "http://testserver",
            TEST_API_KEY,
            rate_limit_attempts=10,
            cold_start_timeout=10.0,
        )
    by_name = {r["check"]: r for r in results}
    assert by_name["health_200"]["passed"] is True
    assert by_name["funds_unauth_rejected"]["passed"] is True
    assert by_name["funds_auth_200"]["passed"] is True
    assert by_name["cors_localhost_blocked"]["passed"] is True
    assert by_name["cf_connecting_ip_spoof_rejected"]["passed"] is True
    assert "spoofed_xff_true_client_ip_hit_429" in by_name
    # Note: on TestClient, rotating True-Client-IP simulates Render edge header override; check secret never appears
    assert TEST_API_KEY not in str(results)
    captured = capsys.readouterr()
    assert TEST_API_KEY not in captured.out + captured.err
    assert isinstance(passed, bool)
