from backend.profitability import calculate_cash_profit, ebay_resale_range, full_housing_cost_verified
from backend.scorer import _estimated_exit_costs, _profit_range


def test_cash_profit_excludes_personal_labor_and_separates_risk_reserve():
    result = calculate_cash_profit(
        resale=300, purchase_price=100, inbound_shipping=10, parts_cost=50,
        parts_status="verified_screenshot", risk_reserve=40, outbound_shipping=15,
        settings={"purchase_tax_rate": 0.1, "purchase_tax_exempt": False,
                  "parts_tax_rate": 0.0, "supplier_shipping": 5, "consumables": 3,
                  "packaging": 2, "buyer_sales_tax_rate": 0.0,
                  "repair_time_hours": 4},
    )
    # Swappa payout is 300 - 9 seller fee - (309 * 3.49% + $0.49) = 279.73.
    # Cash expenses: purchase/shipping/tax 121, parts/supplier/tax 55,
    # consumables/packaging 5, outbound 15. Labor is informational only.
    assert result["cash_profit"] == 83.73
    assert result["risk_reserve"] == 40
    assert result["risk_adjusted_profit"] == 43.73
    assert result["repair_time_hours"] == 4
    assert result["verified_cost_cash_profit"] is None  # planning assumptions remain


def test_swappa_and_ebay_fees_are_independent_and_use_seller_proceeds():
    settings = {"purchase_tax_rate": 0.0, "purchase_tax_exempt": True,
                "parts_tax_rate": 0.0, "buyer_sales_tax_rate": 0.0,
                "inbound_shipping": 0, "supplier_shipping": 0, "consumables": 0,
                "packaging": 0, "ebay_buyer_shipping": 0}
    swappa = calculate_cash_profit(resale=300, purchase_price=0, parts_cost=0,
                                   parts_status="verified_screenshot", settings=settings)
    ebay = calculate_cash_profit(resale=300, purchase_price=0, parts_cost=0,
                                 parts_status="verified_screenshot", resale_channel="ebay",
                                 settings=settings)
    assert swappa["sale"]["buyer_facing_price"] == 309
    assert swappa["sale"]["seller_marketplace_fee"] == 9
    assert swappa["sale"]["seller_payout_before_outbound"] == 279.73
    assert ebay["sale"]["seller_marketplace_fee"] == 41.2
    assert ebay["sale"]["seller_payout_before_outbound"] == 258.8


def test_tax_and_shipping_are_included_in_purchase_ceiling():
    result = calculate_cash_profit(
        resale=500, purchase_price=100, inbound_shipping=10, parts_cost=50,
        parts_status="verified_screenshot", outbound_shipping=20,
        settings={"purchase_tax_rate": 0.1, "purchase_tax_exempt": False,
                  "parts_tax_rate": 0.0, "buyer_sales_tax_rate": 0.0,
                  "supplier_shipping": 0, "consumables": 0, "packaging": 0},
    )
    payout = result["sale"]["seller_payout_before_outbound"]
    expected = round((payout - 10 - 1 - 50 - 20 - 100) / 1.1, 2)
    assert result["max_purchase_prices"]["100"]["max_item_price"] == expected
    assert result["expenses"]["purchase_tax"] == 11
    ceiling = result["max_purchase_prices"]["100"]["max_item_price"]
    at_ceiling = calculate_cash_profit(
        resale=500, purchase_price=ceiling, inbound_shipping=10, parts_cost=50,
        parts_status="verified_screenshot", outbound_shipping=20,
        settings={"purchase_tax_rate": 0.1, "purchase_tax_exempt": False,
                  "parts_tax_rate": 0.0, "buyer_sales_tax_rate": 0.0,
                  "supplier_shipping": 0, "consumables": 0, "packaging": 0},
    )
    assert at_ceiling["cash_profit"] >= 100


def test_missing_repair_cost_disables_precise_profit_and_bid_ceiling():
    result = calculate_cash_profit(resale=400, purchase_price=100, parts_cost=None)
    assert result["available"] is False
    assert result["max_purchase_prices"] == {}
    assert any("incomplete" in note for note in result["assumptions"])


def test_risk_reserve_is_not_deducted_from_scorer_cash_profit():
    profit = _profit_range({"low": 100, "mid": 100, "high": 100}, total_cost=20,
                           estimated_parts_cost=30, risk_buffer=50, available=True)
    assert profit == (50, 50, 50)


def test_ebay_range_never_falls_back_to_swappa():
    research = {"iPhone 13": {"resale_by_storage": {"128GB": {"good": {"mid": 300}}}}}
    assert ebay_resale_range(research, "iPhone 13", "128GB") is None
    research["iPhone 13"]["resale_by_storage"]["128GB"]["ebay_good"] = {"low": 250, "mid": 280, "high": 320}
    assert ebay_resale_range(research, "iPhone 13", "128GB")["mid"] == 280


def test_unverified_full_housing_cost_cannot_produce_a_buying_ceiling():
    assert full_housing_cost_verified({"housing_damage"}, "estimated") is False
    assert full_housing_cost_verified({"housing_damage"}, "verified_screenshot") is True
    assert full_housing_cost_verified({"cracked_screen"}, "estimated") is True


def test_missing_purchase_tax_is_visible_as_zero_planning_assumption(monkeypatch):
    monkeypatch.delenv("PURCHASE_TAX_RATE", raising=False)
    monkeypatch.delenv("PURCHASE_TAX_EXEMPT", raising=False)
    result = calculate_cash_profit(resale=300, purchase_price=100, parts_cost=30)
    assert result["expenses"]["purchase_tax"] == 0
    assert any("Purchase tax rate is unconfigured" in note for note in result["assumptions"])


def test_configured_outbound_shipping_overrides_the_price_tier(monkeypatch):
    monkeypatch.setenv("OUTBOUND_SHIPPING", "31")
    result = _estimated_exit_costs(500, {
        "seller_fee_rate": 0.03, "buyer_fee_rate": 0.03,
        "payment_processing_rate": 0.0349, "payment_processing_fixed": 0.49,
        "payment_processing_base_includes_buyer_fee": True,
        "outbound_shipping_tiers": [{"max_sale_price": None, "cost": 20}],
    })
    assert result["outbound_shipping"] == 31
