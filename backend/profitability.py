"""Cash-profit planning for Notifierr's existing resale and repair estimates."""
from __future__ import annotations

import os
from typing import Any


TARGET_PROFITS = (50, 75, 100, 150, 200)
VERIFIED_PART_STATUSES = {"verified_screenshot", "verified_screenshot_and_page", "user_override"}


def full_housing_cost_verified(flags: set[str], parts_status: str) -> bool:
    """Whether a full-housing listing can receive an acquisition ceiling."""
    return not bool({"housing_damage", "full_housing_replacement"} & flags) or parts_status in VERIFIED_PART_STATUSES


def planning_settings() -> dict[str, Any]:
    """Read optional planning assumptions without changing repository config/data."""
    def optional_float(name: str) -> float | None:
        raw = os.getenv(name)
        return float(raw) if raw not in (None, "") else None

    exempt = os.getenv("PURCHASE_TAX_EXEMPT", "").strip().lower() in {"1", "true", "yes", "on"}
    purchase_tax = 0.0 if exempt else optional_float("PURCHASE_TAX_RATE")
    return {
        "purchase_tax_rate": purchase_tax,
        "purchase_tax_exempt": exempt,
        "inbound_shipping": optional_float("INBOUND_SHIPPING") or 0.0,
        "supplier_shipping": optional_float("SUPPLIER_SHIPPING") or 0.0,
        "parts_tax_rate": optional_float("PARTS_TAX_RATE"),
        "consumables": optional_float("REPAIR_CONSUMABLES") or 0.0,
        "packaging": optional_float("PACKAGING_COST") or 0.0,
        "other_costs": optional_float("OTHER_TRANSACTION_COSTS") or 0.0,
        "outbound_shipping": optional_float("OUTBOUND_SHIPPING"),
        "buyer_sales_tax_rate": optional_float("RESALE_BUYER_TAX_RATE"),
        "swappa_seller_fee_rate": float(os.getenv("SWAPPA_SELLER_FEE_RATE", "0.03")),
        "swappa_buyer_fee_rate": float(os.getenv("SWAPPA_BUYER_FEE_RATE", "0.03")),
        "paypal_rate": float(os.getenv("SWAPPA_PAYPAL_RATE", "0.0349")),
        "paypal_fixed": float(os.getenv("SWAPPA_PAYPAL_FIXED", "0.49")),
        "ebay_fee_rate": float(os.getenv("EBAY_FINAL_VALUE_FEE_RATE", "0.136")),
        "ebay_fee_fixed": float(os.getenv("EBAY_FINAL_VALUE_FEE_FIXED", "0.40")),
        "ebay_buyer_shipping": float(os.getenv("EBAY_BUYER_PAID_SHIPPING", "0")),
        "risk_reserve": optional_float("RISK_RESERVE"),
        "repair_time_hours": optional_float("REPAIR_TIME_HOURS"),
    }


def _swappa_payout(ask: float, settings: dict[str, Any], buyer_tax: float) -> tuple[float, dict[str, float]]:
    buyer_fee = ask * settings["swappa_buyer_fee_rate"]
    tax_amount = (ask + buyer_fee) * buyer_tax
    seller_fee = ask * settings["swappa_seller_fee_rate"]
    # PayPal processes the seller's transaction including Swappa buyer fee and tax.
    processing = (ask + buyer_fee + tax_amount) * settings["paypal_rate"] + settings["paypal_fixed"]
    return ask - seller_fee - processing, {
        "seller_ask": ask,
        "buyer_facing_price": ask + buyer_fee,
        "buyer_paid_shipping": 0.0,
        "buyer_sales_tax_assumption": tax_amount,
        "seller_marketplace_fee": seller_fee,
        "seller_payment_processing_fee": processing,
        "seller_payout_before_outbound": round(ask - seller_fee - processing, 2),
    }


def _ebay_payout(ask: float, settings: dict[str, Any], buyer_tax: float) -> tuple[float, dict[str, float]]:
    shipping = settings["ebay_buyer_shipping"]
    tax_amount = (ask + shipping) * buyer_tax
    fee = (ask + shipping + tax_amount) * settings["ebay_fee_rate"] + settings["ebay_fee_fixed"]
    return ask + shipping - fee, {
        "seller_listing_price": ask,
        "buyer_facing_price_before_tax": ask + shipping,
        "buyer_paid_shipping": shipping,
        "buyer_sales_tax_assumption": tax_amount,
        "seller_marketplace_fee": fee,
        "seller_payout_before_outbound": round(ask + shipping - fee, 2),
    }


def calculate_cash_profit(
    *, resale: float, purchase_price: float, inbound_shipping: float = 0.0,
    parts_cost: float | None, parts_status: str = "estimated",
    resale_channel: str = "swappa", settings: dict[str, Any] | None = None,
    risk_reserve: float = 0.0, outbound_shipping: float = 0.0,
    inbound_shipping_verified: bool = False,
) -> dict[str, Any]:
    cfg = {**planning_settings(), **(settings or {})}
    if not inbound_shipping_verified and inbound_shipping == 0:
        inbound_shipping = float(cfg["inbound_shipping"])
    reserve = max(0.0, float(risk_reserve or cfg["risk_reserve"] or 0.0))
    assumptions: list[str] = []
    assumption_envs = [
        ("SUPPLIER_SHIPPING", "Supplier shipping"),
        ("REPAIR_CONSUMABLES", "Repair consumables"),
        ("PACKAGING_COST", "Packaging"),
        ("OTHER_TRANSACTION_COSTS", "Other transaction costs"),
    ]
    if not inbound_shipping_verified and not os.getenv("INBOUND_SHIPPING"):
        assumption_envs.append(("INBOUND_SHIPPING", "Inbound shipping"))
    for env_name, label in assumption_envs:
        if not os.getenv(env_name):
            assumptions.append(f"{label} is unconfigured; planning value uses $0.")
    purchase_tax_rate = cfg["purchase_tax_rate"]
    if purchase_tax_rate is None:
        purchase_tax_rate = 0.0
        assumptions.append("Purchase tax rate is unconfigured; planning value uses $0.")
    elif not cfg["purchase_tax_exempt"]:
        assumptions.append("Configured purchase tax rate applied to item price plus inbound shipping.")
    if cfg["parts_tax_rate"] is None:
        parts_tax = 0.0
        if parts_cost:
            assumptions.append("Parts tax is unconfigured; planning value uses $0.")
    else:
        parts_tax = float(parts_cost or 0) * cfg["parts_tax_rate"]
    if cfg["buyer_sales_tax_rate"] is None:
        buyer_tax = 0.0
        assumptions.append("Resale buyer sales tax is destination-dependent and unconfigured; fee-base planning uses $0.")
    else:
        buyer_tax = cfg["buyer_sales_tax_rate"]
    if parts_cost is None:
        return {"available": False, "cash_profit": None, "risk_adjusted_profit": None,
                "risk_reserve": round(reserve, 2), "repair_time_hours": cfg["repair_time_hours"],
                "roi": None, "confidence": "low", "assumptions": assumptions + ["Required repair cost is incomplete; profit and buying ceiling are unavailable."],
                "max_purchase_prices": {}, "ceiling_unavailable_reason": "Required repair cost is incomplete.", "channel": resale_channel}
    if resale <= 0:
        return {"available": False, "cash_profit": None, "risk_adjusted_profit": None,
                "roi": None, "confidence": "low", "assumptions": assumptions + ["No resale evidence for this channel."],
                "risk_reserve": round(reserve, 2), "repair_time_hours": cfg["repair_time_hours"],
                "max_purchase_prices": {}, "ceiling_unavailable_reason": "No resale evidence for this channel.", "channel": resale_channel}
    if parts_status not in VERIFIED_PART_STATUSES:
        assumptions.append("Replacement part cost is provisional, not a verified transaction cost.")
    if resale_channel == "swappa":
        payout, sale = _swappa_payout(resale, cfg, buyer_tax)
    elif resale_channel == "ebay":
        payout, sale = _ebay_payout(resale, cfg, buyer_tax)
    else:
        return {"available": False, "cash_profit": None, "risk_adjusted_profit": None,
                "roi": None, "confidence": "low", "assumptions": ["Unsupported resale channel."],
                "max_purchase_prices": {}, "channel": resale_channel}
    purchase_tax = (purchase_price + inbound_shipping) * purchase_tax_rate
    parts_shipping = cfg["supplier_shipping"]
    consumables = cfg["consumables"]
    packaging = cfg["packaging"]
    other_costs = cfg["other_costs"]
    cash_expenses = purchase_price + inbound_shipping + purchase_tax + parts_cost + parts_tax + parts_shipping + consumables + packaging + other_costs + outbound_shipping + max(0.0, resale - payout)
    profit = payout - outbound_shipping - purchase_price - inbound_shipping - purchase_tax - parts_cost - parts_tax - parts_shipping - consumables - packaging - other_costs
    ceilings: dict[str, Any] = {}
    fixed = (inbound_shipping + inbound_shipping * purchase_tax_rate + parts_cost + parts_tax
             + parts_shipping + consumables + packaging + other_costs + outbound_shipping)
    for target in TARGET_PROFITS:
        # fixed already includes inbound shipping, which is also taxed; do not
        # subtract it again after solving for the item price.
        ceiling = (payout - fixed - target) / (1 + purchase_tax_rate)
        ceilings[str(target)] = {
            "max_item_price": round(max(0.0, ceiling), 2) if ceiling >= 0 else None,
            "target_cash_profit": target,
            "assumptions": list(assumptions),
        }
    return {
        "available": True,
        "cash_profit": round(profit, 2),
        "risk_reserve": round(reserve, 2),
        "risk_adjusted_profit": round(profit - reserve, 2),
        "roi": round(profit / cash_expenses, 4) if cash_expenses > 0 else None,
        "confidence": "low" if assumptions else "medium",
        "repair_time_hours": cfg["repair_time_hours"],
        "channel": resale_channel,
        "sale": {**sale, "seller_payout_after_outbound": round(payout - outbound_shipping, 2)},
        "expenses": {"purchase_price": purchase_price, "inbound_shipping": inbound_shipping,
                     "purchase_tax": round(purchase_tax, 2), "parts": parts_cost,
                     "parts_tax": round(parts_tax, 2), "supplier_shipping": parts_shipping,
                     "consumables": consumables, "packaging": packaging,
                     "other_costs": other_costs,
                     "outbound_shipping": outbound_shipping},
        "max_purchase_prices": ceilings,
        "assumptions": assumptions,
        "verified_cost_cash_profit": None,
        "verified_cost_note": "Available only after actual purchase, repair, and sale expenses are recorded.",
    }


def ebay_resale_range(research: dict[str, Any], model: str, storage: str) -> dict[str, float] | None:
    """Return only explicit eBay resale evidence; Swappa estimates are never substituted."""
    try:
        record = research[model]["resale_by_storage"][storage]["ebay_good"]
        values = {key: float(record[key]) for key in ("low", "mid", "high")}
        return values if values["mid"] > 0 else None
    except (KeyError, TypeError, ValueError):
        return None
