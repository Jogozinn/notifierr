"""Offline pricing evidence normalization for staging/shadow evaluation.

This module deliberately does not feed production scoring. It accepts normalized
CSV evidence so authenticated platform exports can be reviewed without scraping
or changing the bundled pricing baselines.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from statistics import median
from typing import Any


SUPPLIER_PRIORITY = ("injuredgadgets", "mobilesentrix", "repairpartsusa")
REFRESH_TARGET_HOURS = {
    "supplier_stock": 6,
    "supplier_price": 24,
    "resale_benchmarks": 24 * 7,
    "verified_sold_snapshot": 72,
    "platform_fees": 24 * 30,
}
CSV_FIELDS = (
    "record_type", "source", "source_record_id", "model", "storage", "carrier",
    "condition", "repair_disclosure", "sale_type", "price", "currency",
    "observed_at", "sold_at", "supplier", "sku", "part_type", "stock_status",
    "stock_observed_at", "supplier_shipping", "warranty", "compatibility",
    "technology", "refresh_rate_hz", "ic_transfer_required", "install_concerns", "url",
)
ALLOWED_SUPPLIERS = set(SUPPLIER_PRIORITY)
SALE_SOURCES = {"swappa", "ebay"}
VALID_CARRIERS = {"unlocked", "att", "t-mobile", "verizon", "other", "unknown"}


def load_normalized_csv(path: Path) -> list[dict[str, str]]:
    """Load the documented normalized import template, requiring all headers."""
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = set(CSV_FIELDS) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing CSV columns: {', '.join(sorted(missing))}")
        return [dict(row) for row in reader]


def normalize_evidence(rows: list[dict[str, Any]], *, as_of: date | None = None) -> dict[str, Any]:
    """Validate evidence and summarize completed sale comps and supplier quotes.

    Asking prices are excluded from sale benchmarks. Each accepted record retains
    its source identity and URL; results are a shadow artifact, never a baseline.
    """
    as_of = as_of or datetime.now(timezone.utc).date()
    sales: list[dict[str, Any]] = []
    aggregate_benchmarks: list[dict[str, Any]] = []
    supplier_quotes: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    seen_sale_ids: set[tuple[str, str]] = set()
    for row_number, source_row in enumerate(rows, start=2):
        row = {str(k): ("" if v is None else str(v).strip()) for k, v in source_row.items()}
        kind = row.get("record_type", "").lower()
        source = row.get("source", "").lower()
        try:
            price = float(row["price"])
            if price <= 0:
                raise ValueError("price must be positive")
            _parse_date(row.get("observed_at"))
            if kind == "aggregate_benchmark":
                if source != "swappa":
                    raise ValueError("aggregate benchmark source must be Swappa")
                if row.get("sale_type", "").lower() != "aggregate_average_sale":
                    raise ValueError("aggregate benchmark must identify an average sale metric")
                if not row.get("model") or not row.get("storage") or not row.get("url"):
                    raise ValueError("aggregate benchmark requires model, storage, and source URL")
                observed = _parse_date(row.get("observed_at"))
                carrier = (row.get("carrier") or "unknown").lower()
                if carrier not in VALID_CARRIERS:
                    carrier = "other"
                aggregate_benchmarks.append({
                    **row, "price": round(price, 2), "source": source,
                    "carrier": carrier, "evidence_type": "aggregate_average_sale",
                    "observed_date": observed.isoformat(),
                    "freshness": _freshness(row.get("observed_at"), as_of, REFRESH_TARGET_HOURS["resale_benchmarks"]),
                })
            elif kind == "sale":
                if source not in SALE_SOURCES:
                    raise ValueError("sale source must be Swappa or eBay")
                if row.get("sale_type", "").lower() != "completed_sale":
                    raise ValueError("only completed_sale evidence enters sold benchmarks")
                sold_at = _parse_date(row.get("sold_at"))
                if not row.get("source_record_id"):
                    raise ValueError("completed sale requires source_record_id")
                if not row.get("url") or not row.get("currency") or not row.get("model"):
                    raise ValueError("completed sale requires source URL, currency, and model")
                sale_identity = (source, row["source_record_id"])
                if sale_identity in seen_sale_ids:
                    raise ValueError("duplicate completed-sale source_record_id")
                seen_sale_ids.add(sale_identity)
                carrier = (row.get("carrier") or "unknown").lower()
                if carrier not in VALID_CARRIERS:
                    carrier = "other"
                sales.append({
                    **row, "price": round(price, 2), "source": source,
                    "carrier": carrier, "sold_date": sold_at.isoformat(),
                    "freshness": _freshness(row.get("observed_at"), as_of, REFRESH_TARGET_HOURS["verified_sold_snapshot"]),
                })
            elif kind == "supplier_quote":
                supplier = row.get("supplier", "").lower().replace(" ", "")
                supplier = {"injuredgadgets": "injuredgadgets", "mobilesentrix": "mobilesentrix",
                            "repairpartsusa": "repairpartsusa"}.get(supplier, supplier)
                if supplier not in ALLOWED_SUPPLIERS:
                    raise ValueError("supplier is outside the configured priority set")
                if not row.get("model") or not row.get("part_type") or not row.get("url"):
                    raise ValueError("supplier quote requires model, part_type, and source URL")
                observed = _parse_date(row.get("observed_at"))
                stock_observed = row.get("stock_observed_at") or row.get("observed_at")
                shipping = float(row["supplier_shipping"]) if row.get("supplier_shipping") else None
                if shipping is not None and shipping < 0:
                    raise ValueError("supplier_shipping cannot be negative")
                supplier_quotes.append({
                    **row, "supplier": supplier, "price": round(price, 2),
                    "supplier_shipping": round(shipping, 2) if shipping is not None else None,
                    "supplier_shipping_complete": shipping is not None,
                    "observed_date": observed.isoformat(),
                    "supplier_priority": SUPPLIER_PRIORITY.index(supplier) + 1,
                    "quality": "verified_source_quote",
                    "price_freshness": _freshness(row.get("observed_at"), as_of, REFRESH_TARGET_HOURS["supplier_price"]),
                    "stock_freshness": _freshness(stock_observed, as_of, REFRESH_TARGET_HOURS["supplier_stock"]),
                })
            else:
                raise ValueError("record_type must be sale, aggregate_benchmark, or supplier_quote")
        except (KeyError, TypeError, ValueError) as exc:
            rejected.append({"row": row_number, "reason": str(exc)})

    sale_groups: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
    for sale in sales:
        key = tuple(sale.get(name, "") or "unknown" for name in (
            "model", "storage", "carrier", "condition", "repair_disclosure", "source"
        ))
        sale_groups[key].append(sale)
    benchmarks: list[dict[str, Any]] = []
    for key, group in sorted(sale_groups.items()):
        recent = []
        for days in (30, 60, 90):
            cutoff = as_of - timedelta(days=days)
            matching = [g for g in group if date.fromisoformat(g["sold_date"]) >= cutoff]
            recent.append({
                "days": days, "sample_size": len(matching),
                "median_completed_sale": round(median(g["price"] for g in matching), 2) if matching else None,
            })
        benchmarks.append({
            "model": key[0], "storage": key[1], "carrier": key[2],
            "condition": key[3], "repair_disclosure": key[4], "source": key[5],
            "evidence_type": "completed_sales", "sample_size": len(group),
            "median_completed_sale": round(median(g["price"] for g in group), 2),
            "benchmark_freshness": _freshness(
                max((g["observed_at"] for g in group), key=_parse_date),
                as_of, REFRESH_TARGET_HOURS["resale_benchmarks"],
            ),
            "windows": recent,
            "source_record_ids": [g["source_record_id"] for g in group],
        })
    return {
        "schema_version": 1,
        "mode": "shadow_only",
        "as_of": as_of.isoformat(),
        "refresh_targets_hours": dict(REFRESH_TARGET_HOURS),
        "supplier_priority": list(SUPPLIER_PRIORITY),
        "sales_count": len(sales),
        "aggregate_benchmark_count": len(aggregate_benchmarks),
        "supplier_quote_count": len(supplier_quotes),
        "rejected_count": len(rejected),
        "benchmarks": benchmarks,
        "aggregate_benchmarks": aggregate_benchmarks,
        "supplier_quotes": supplier_quotes,
        "rejected_rows": rejected,
        "source_records": sales,
    }


def write_shadow_snapshot(payload: dict[str, Any], path: Path) -> None:
    """Write only to an explicitly provided staging path, atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    json.loads(tmp.read_text(encoding="utf-8"))
    tmp.replace(path)


def _parse_date(value: str | None) -> date:
    if not value:
        raise ValueError("date is required")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        try:
            return date.fromisoformat(value[:10])
        except ValueError as exc:
            raise ValueError(f"invalid ISO date: {value}") from exc


def _freshness(value: str | None, as_of: date, target_hours: int) -> dict[str, Any]:
    observed = _parse_date(value)
    date_only = len(value or "") <= 10
    if date_only:
        age_hours = max(0, (as_of - observed).days * 24)
        upper_bound = age_hours + 24
        status = "stale" if age_hours > target_hours else "within_target" if upper_bound <= target_hours else "unknown"
    else:
        observed_at = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if observed_at.tzinfo is None:
            observed_at = observed_at.replace(tzinfo=timezone.utc)
        reference = datetime.combine(as_of + timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc)
        age_hours = max(0, int((reference - observed_at.astimezone(timezone.utc)).total_seconds() // 3600))
        status = "stale" if age_hours > target_hours else "within_target"
    return {
        "observed_at": value,
        "age_hours_lower_bound": age_hours,
        "target_hours": target_hours,
        "status": status,
        "precision": "date_only" if date_only else "date_and_time",
    }
