"""Small presentation projections; classification and eligibility stay in main/alerting."""

CARD_FIELDS = (
    "item_id",
    "title",
    "item_url",
    "image_url",
    "model",
    "storage_capacity",
    "seller_username",
    "seller_feedback_score",
    "seller_feedback_percentage",
    "price",
    "shipping",
    "total_cost",
    "score",
    "status",
    "user_status",
    "item_type",
    "item_type_reason",
    "availability_status",
    "buying_option_summary",
    "item_age_label",
    "item_age_minutes",
    "stale",
    "fresh_for_active_queue",
    "estimated_profit",
    "estimated_profit_available",
    "profit_low",
    "profit_mid",
    "profit_high",
    "estimated_parts_cost",
    "estimated_parts_cost_available",
    "resale_mid",
    "resale_value",
    "risk_buffer",
    "parts_pricing_status",
    "parts_pricing_label",
    "parts_pricing_note",
    "pricing_confidence",
    "manual_review_needed",
    "manual_review_reason",
    "hard_reject_flags",
    "risk_flags",
    "positive_flags",
    "alert_eligible",
    "alert_tier",
    "tier_eligible",
    "alert_decision",
    "resale_source",
    "storage_resale_warning",
    "alert_blocking_reasons",
    "alert_soft_warnings",
    "alert_confidence",
    "successfully_notified",
    "feedback_label",
    "outcome_status",
    "actual_net_profit",
    "updated_at",
)


def card(item):
    """Full evidence, correction editors and research are loaded through detail."""
    result = {key: item[key] for key in CARD_FIELDS if key in item}
    analysis = item.get("cash_profit_analysis") or {}
    if "available" in analysis:
        result["cash_profit_available"] = analysis["available"]
    if "risk_reserve" in analysis:
        result["planning_risk_reserve"] = analysis["risk_reserve"]
    return result
