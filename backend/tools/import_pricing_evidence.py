from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from backend.pricing_intelligence import load_normalized_csv, normalize_evidence, write_shadow_snapshot


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate normalized Swappa/eBay sales, aggregate benchmarks, and supplier quotes into a shadow-only snapshot."
    )
    parser.add_argument("--input", required=True, type=Path, help="Normalized CSV evidence file")
    parser.add_argument("--output", required=True, type=Path, help="Staging snapshot path (never a production baseline)")
    parser.add_argument("--as-of", type=date.fromisoformat, help="ISO date for deterministic 30/60/90-day windows")
    args = parser.parse_args()
    payload = normalize_evidence(load_normalized_csv(args.input), as_of=args.as_of)
    write_shadow_snapshot(payload, args.output)
    print(
        f"Shadow snapshot written: {args.output}; sales={payload['sales_count']}, "
        f"aggregate_benchmarks={payload['aggregate_benchmark_count']}, "
        f"supplier_quotes={payload['supplier_quote_count']}, rejected={payload['rejected_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
