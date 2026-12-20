"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = REPO_ROOT / "data" / "api_snapshot.db"
DEFAULT_CORS_ORIGINS = ("http://localhost:3000", "http://localhost:8000")


def _parse_api_key_hashes(raw: str | None) -> frozenset[str]:
    if not raw:
        return frozenset()
    hashes: list[str] = []
    for item in raw.split(","):
        cleaned = item.strip().lower()
        if len(cleaned) == 64 and all(ch in "0123456789abcdef" for ch in cleaned):
            hashes.append(cleaned)
    return frozenset(hashes)


def _parse_cors_origins(raw: str | None) -> tuple[str, ...]:
    # Unset (None) keeps local dev defaults; explicitly empty string ("") disables all cross-origin access.
    if raw is None:
        return DEFAULT_CORS_ORIGINS
    origins = [item.strip() for item in raw.split(",") if item.strip()]
    return tuple(origins)


@dataclass(frozen=True)
class Settings:
    """Immutable service settings."""

    db_path: Path = DEFAULT_DB_PATH
    api_key_hashes: frozenset[str] = frozenset()
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60
    auth_fail_rate_limit_requests: int = 10
    rate_limit_max_buckets: int = 10_000
    trusted_proxy_hops: int = 1
    cors_allowed_origins: tuple[str, ...] = DEFAULT_CORS_ORIGINS
    app_env: str = "development"
    app_version: str = "1.0.0"

    @classmethod
    def from_env(cls) -> "Settings":
        db_raw = os.getenv("API_DB_PATH")
        db_path = Path(db_raw) if db_raw else DEFAULT_DB_PATH
        return cls(
            db_path=db_path,
            api_key_hashes=_parse_api_key_hashes(os.getenv("API_KEY_HASHES")),
            rate_limit_requests=max(1, int(os.getenv("RATE_LIMIT_REQUESTS", "60"))),
            rate_limit_window_seconds=max(1, int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))),
            auth_fail_rate_limit_requests=max(1, int(os.getenv("AUTH_FAIL_RATE_LIMIT_REQUESTS", "10"))),
            rate_limit_max_buckets=max(100, int(os.getenv("RATE_LIMIT_MAX_BUCKETS", "10000"))),
            trusted_proxy_hops=max(1, int(os.getenv("TRUSTED_PROXY_HOPS", "1"))),
            cors_allowed_origins=_parse_cors_origins(os.getenv("CORS_ALLOWED_ORIGINS")),
            app_env=os.getenv("APP_ENV", "development"),
            app_version="1.0.0",
        )
