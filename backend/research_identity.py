"""Semantic identity: export time, retention bookkeeping and compression are not evidence."""

import gzip
import hashlib
import json

VOLATILE = {
    "generated_at",
    "archived_at",
    "age_at_archive_minutes",
    "updated_at",
    "created_at",
    "last_seen_at",
}


def canonical(value):
    if isinstance(value, dict):
        return {k: canonical(v) for k, v in sorted(value.items()) if k not in VOLATILE}
    if isinstance(value, list):
        return [canonical(v) for v in value]
    return value


def evidence_hash(value):
    return hashlib.sha256(
        json.dumps(
            canonical(value), sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()


def bundle_hash(data: bytes):
    rows = [
        json.loads(line) for line in gzip.decompress(data).splitlines() if line.strip()
    ]
    evidence = [row for row in rows if row.get("type") == "evidence"]
    return evidence_hash(
        sorted(
            evidence, key=lambda row: (str(row.get("user_id")), str(row.get("item_id")))
        )
    )
