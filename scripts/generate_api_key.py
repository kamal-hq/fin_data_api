"""Generate a cryptographically random API key and its SHA-256 hash.

Keep the raw key private (consumer env var or Power BI parameter) and store ONLY
the SHA-256 hash inside API_KEY_HASHES on the server.
"""

from __future__ import annotations

import hashlib
import secrets


def main() -> None:
    raw_key = f"fda_{secrets.token_urlsafe(32)}"
    digest = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
    print("RAW_API_KEY (share securely with consumer, NEVER commit to git):")
    print(raw_key)
    print("\nSHA256_HASH (store in Render/env var API_KEY_HASHES):")
    print(digest)


if __name__ == "__main__":
    main()
