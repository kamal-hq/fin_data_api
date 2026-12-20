"""Generate, verify, and rotate high-entropy API keys for fin_data_api.

Keep raw keys strictly private (consumer env var or Power Query parameter) and
store ONLY lowercase 64-char SHA-256 hex digests inside API_KEY_HASHES.
"""

from __future__ import annotations

import argparse
import hashlib
import math
import secrets
import sys


MIN_KEY_LENGTH = 32
MIN_ENTROPY_BITS = 128.0


def hash_api_key(raw_key: str) -> str:
    """Return lowercase 64-char SHA-256 hex digest of an API key."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def estimate_entropy_bits(raw_key: str) -> float:
    """Estimate Shannon-like pool entropy assuming URL-safe base64 alphabet (64 symbols)."""
    if not raw_key:
        return 0.0
    unique_chars = len(set(raw_key))
    alphabet_size = max(unique_chars, 64) if all(ch.isalnum() or ch in "-_" for ch in raw_key) else max(unique_chars, 2)
    return len(raw_key) * math.log2(alphabet_size)


def generate_key_pair() -> tuple[str, str, float]:
    """Generate a CSPRNG API key (~256 bits) and its SHA-256 hash."""
    token = secrets.token_urlsafe(32)
    raw_key = f"fda_{token}"
    entropy_bits = len(token) * 6.0  # 32 random bytes = 256 bits from secrets.token_urlsafe
    if len(raw_key) < MIN_KEY_LENGTH or entropy_bits < MIN_ENTROPY_BITS:
        raise RuntimeError("Generated key failed minimum entropy policy.")
    return raw_key, hash_api_key(raw_key), entropy_bits


def _is_valid_sha256_hex(value: str) -> bool:
    cleaned = value.strip().lower()
    return len(cleaned) == 64 and all(ch in "0123456789abcdef" for ch in cleaned)


def build_rotated_hashes(old_hashes_csv: str, new_hash: str) -> str:
    """Combine valid existing SHA-256 hashes with a newly generated hash for zero-downtime rotation."""
    entries = [h.strip().lower() for h in old_hashes_csv.split(",") if h.strip()]
    for entry in entries:
        if not _is_valid_sha256_hex(entry):
            raise ValueError(f"Invalid SHA-256 hex digest length/format: {entry[:12]}...")
    if new_hash not in entries:
        entries.append(new_hash)
    return ",".join(entries)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate or rotate SHA-256 hashed API keys.")
    parser.add_argument(
        "--rotate-existing",
        default="",
        help="Comma-separated existing SHA-256 hash(es) to retain during zero-downtime key rotation.",
    )
    parser.add_argument(
        "--verify-key",
        default="",
        help="Check whether a candidate raw key satisfies length/entropy policy and print only its SHA-256 hash.",
    )
    args = parser.parse_args()

    if args.verify_key:
        candidate = args.verify_key.strip()
        entropy = estimate_entropy_bits(candidate)
        ok = len(candidate) >= MIN_KEY_LENGTH and entropy >= MIN_ENTROPY_BITS
        print(f"Length: {len(candidate)} chars (min {MIN_KEY_LENGTH})")
        print(f"Estimated entropy upper bound: {entropy:.1f} bits (min {MIN_ENTROPY_BITS:.0f})")
        print(f"Meets policy: {ok}")
        print(f"SHA256_HASH: {hash_api_key(candidate)}")
        return 0 if ok else 1

    raw_key, digest, entropy_bits = generate_key_pair()
    print(f"Generated CSPRNG key ({len(raw_key)} chars, {entropy_bits:.0f} bits random entropy).")
    print("RAW_API_KEY (share securely with consumer, NEVER commit to git):")
    print(raw_key)
    print("\nSHA256_HASH (store in Render/env var API_KEY_HASHES):")
    print(digest)

    if args.rotate_existing.strip():
        combined = build_rotated_hashes(args.rotate_existing, digest)
        print("\nROTATED_API_KEY_HASHES (zero-downtime transition value):")
        print(combined)
        print("Rotation step: deploy ROTATED_API_KEY_HASHES -> update consumers -> remove old hash.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
