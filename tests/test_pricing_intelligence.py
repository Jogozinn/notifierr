from datetime import date

from backend.pricing_intelligence import normalize_evidence


def _row(**overrides):
    row = {
        "record_type": "sale", "source": "swappa", "source_record_id": "sale-1",
        "model": "iPhone 15 Pro", "storage": "256GB", "carrier": "unlocked",
        "condition": "good", "repair_disclosure": "aftermarket_screen_disclosed",
        "sale_type": "completed_sale", "price": "500", "currency": "USD",
        "observed_at": "2026-10-15T12:00:00Z", "sold_at": "2026-10-15",
        "supplier": "", "sku": "", "part_type": "", "stock_status": "", "url": "https://example.test/sale-1",
    }
    row.update(overrides)
    return row


def test_only_completed_actual_sales_enter_separate_carrier_and_disclosure_benchmarks():
    rows = [
        _row(source_record_id="s1", price="500", sold_at="2026-10-15"),
        _row(source_record_id="s2", price="480", sold_at="2026-09-01"),
        _row(source_record_id="s3", source="ebay", carrier="att", repair_disclosure="original", price="430"),
        _row(source_record_id="ask", sale_type="asking_price", price="700"),
        _row(source_record_id="s1", price="500", sold_at="2026-10-15"),
    ]
    result = normalize_evidence(rows, as_of=date(2026, 10, 16))
    assert result["sales_count"] == 3
    assert result["rejected_count"] == 2
    unlocked = next(b for b in result["benchmarks"] if b["carrier"] == "unlocked")
    assert unlocked["sample_size"] == 2
    assert unlocked["median_completed_sale"] == 490
    assert unlocked["repair_disclosure"] == "aftermarket_screen_disclosed"
    assert [w["sample_size"] for w in unlocked["windows"]] == [1, 2, 2]
    assert next(b for b in result["benchmarks"] if b["carrier"] == "att")["median_completed_sale"] == 430


def test_aggregate_average_sale_is_retained_separately_from_transaction_sales():
    result = normalize_evidence([
        _row(record_type="aggregate_benchmark", source_record_id="swappa-17-256",
             model="iPhone 17", storage="256GB", carrier="unknown",
             condition="unknown", repair_disclosure="unknown",
             sale_type="aggregate_average_sale", price="742",
             sold_at="", observed_at="2026-10-16",
             url="https://swappa.com/prices/apple-iphone-17"),
        _row(source_record_id="transaction-1", price="700"),
    ], as_of=date(2026, 10, 16))
    assert result["sales_count"] == 1
    assert result["aggregate_benchmark_count"] == 1
    assert result["aggregate_benchmarks"][0]["price"] == 742
    assert result["aggregate_benchmarks"][0]["evidence_type"] == "aggregate_average_sale"


def test_supplier_quotes_keep_each_source_and_priority_without_assuming_stock():
    base = _row(record_type="supplier_quote", source="", source_record_id="", sale_type="",
                supplier="RepairPartsUSA", model="iPhone 15 Pro", part_type="screen_oled",
                sku="R-1", price="92.00", stock_status="unknown",
                url="https://parts.example.test/p/1")
    ig = dict(base, supplier="InjuredGadgets", sku="IG-1", price="110")
    result = normalize_evidence([base, ig], as_of=date(2026, 10, 16))
    assert result["supplier_quote_count"] == 2
    assert result["supplier_quotes"][0]["supplier_priority"] == 3
    assert result["supplier_quotes"][1]["supplier_priority"] == 1
    assert result["supplier_quotes"][0]["stock_status"] == "unknown"
    assert result["supplier_quotes"][0]["stock_freshness"]["status"] == "stale"
    assert result["mode"] == "shadow_only"


def test_invalid_supplier_and_nonpositive_sale_are_rejected():
    supplier = _row(record_type="supplier_quote", supplier="unknown-shop", model="iPhone 15",
                    part_type="battery", url="https://example.test")
    zero_sale = _row(source_record_id="zero", price="0")
    result = normalize_evidence([supplier, zero_sale], as_of=date(2026, 10, 16))
    assert result["sales_count"] == 0
    assert result["supplier_quote_count"] == 0
    assert result["rejected_count"] == 2


def test_old_quote_and_sold_snapshot_are_marked_stale():
    old_quote = _row(record_type="supplier_quote", source="", source_record_id="", sale_type="",
                     supplier="InjuredGadgets", model="iPhone 15", part_type="battery",
                     url="https://example.test/part", observed_at="2026-10-14T00:00:00Z")
    old_sale = _row(source_record_id="old", observed_at="2026-10-12T00:00:00Z", sold_at="2026-10-11")
    result = normalize_evidence([old_quote, old_sale], as_of=date(2026, 10, 16))
    assert result["supplier_quotes"][0]["price_freshness"]["status"] == "stale"
    assert result["source_records"][0]["freshness"]["status"] == "stale"
