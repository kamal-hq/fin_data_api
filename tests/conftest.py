"""Shared pytest fixtures for fin_data_api tests."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.auth import hash_api_key
from app.config import Settings
from app.main import create_app


TEST_API_KEY = "test-only-api-key-not-for-prod"
SNAPSHOT_DB_PATH = REPO_ROOT / "data" / "api_snapshot.db"


@pytest.fixture()
def settings() -> Settings:
    return Settings(
        db_path=SNAPSHOT_DB_PATH,
        api_key_hashes=frozenset({hash_api_key(TEST_API_KEY)}),
        rate_limit_requests=200,
        rate_limit_window_seconds=60,
        cors_allowed_origins=("http://localhost:3000", "https://allowed.example.com"),
        app_env="test",
    )


@pytest.fixture()
def client(settings: Settings) -> TestClient:
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_headers() -> dict[str, str]:
    return {"X-API-Key": TEST_API_KEY}


@pytest.fixture()
def tight_rate_client() -> TestClient:
    tight_settings = Settings(
        db_path=SNAPSHOT_DB_PATH,
        api_key_hashes=frozenset({hash_api_key(TEST_API_KEY)}),
        rate_limit_requests=3,
        rate_limit_window_seconds=60,
        cors_allowed_origins=("http://localhost:3000",),
        app_env="test-rate-limit",
    )
    app = create_app(tight_settings)
    with TestClient(app) as test_client:
        yield test_client
