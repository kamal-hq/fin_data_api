"""Hashed API key authentication using constant-time digest comparison."""

from __future__ import annotations

import hashlib
import hmac

from fastapi import HTTPException, Request, Security, status
from fastapi.security import APIKeyHeader


api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def hash_api_key(raw_key: str) -> str:
    """Return lowercase 64-char SHA-256 hex digest of an API key."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def require_api_key(
    request: Request,
    api_key: str | None = Security(api_key_header),
) -> str:
    """Validate X-API-Key against configured SHA-256 hashes (fail-closed)."""
    if api_key is None or not api_key.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-API-Key header.",
        )

    candidate_hash = hash_api_key(api_key.strip())
    configured_hashes: frozenset[str] = request.app.state.settings.api_key_hashes

    # Always iterate every configured hash in constant time (fail closed when empty).
    matched = False
    for valid_hash in configured_hashes:
        is_same = hmac.compare_digest(candidate_hash, valid_hash)
        matched = matched or is_same

    if not matched:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key.",
        )

    key_id = candidate_hash[:8]
    request.state.key_id = key_id
    return key_id
