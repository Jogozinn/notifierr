"""Offline, immutable-evidence comparison. There is deliberately no production write mode."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from .alerting import evaluate_alert_decision
from .research_candidates import (
    POLICIES,
    asserted,
    configure,
    context_states,
    isolated_scorer,
    normalized,
)
from .research_identity import evidence_hash

INPUT_FIELDS = (
    "item_id",
    "title",
    "price",
    "shipping",
    "total_cost",
    "condition",
    "raw_description",
    "raw_json",
    "category",
    "categories",
    "aspects",
    "localizedAspects",
    "itemSpecifics",
    "availability_status",
    "item_age_minutes",
    "stale",
    "fresh_for_active_queue",
    "user_status",
    "detail_fetch_reason",
    "user_item_correction",
)
RECORDED_FIELDS = (
    "score",
    "status",
    "model",
    "storage_capacity",
    "hard_reject_flags",
    "positive_flags",
    "risk_flags",
    "estimated_parts_cost",
    "estimated_parts_cost_available",
    "profit_low",
    "profit_mid",
    "profit_high",
    "resale_mid",
    "risk_buffer",
    "manual_review_reason",
    "alert_decision",
)


def frozen_case(
    item, *, finding_keys=(), traces=(), captured_at=None, uncertainties=()
):
    return {
        "listing": {k: copy.deepcopy(item[k]) for k in INPUT_FIELDS if k in item},
        "finding_keys": list(finding_keys),
        "recorded_decision": {k: copy.deepcopy(item.get(k)) for k in RECORDED_FIELDS},
        "historical_decisions": copy.deepcopy(list(traces)),
        "provenance": {
            "kind": "stored_production_listing",
            "captured_at": captured_at,
            "description_length": len(item.get("raw_description") or ""),
        },
        "uncertainties": list(uncertainties),
    }


def source_fingerprints():
    root = Path(__file__).parent
    return {
        name: hashlib.sha256((root / name).read_bytes()).hexdigest()
        for name in (
            "scorer.py",
            "alerting.py",
            "profitability.py",
            "research_candidates.py",
            "research_replay.py",
        )
    }


def evaluate(module, listing, context, policies=()):
    original = copy.deepcopy(listing)
    # Persisted decisions must never leak into a fresh scoring calculation.
    fields = {
        k: copy.deepcopy(listing[k])
        for k in (
            "item_id",
            "title",
            "price",
            "shipping",
            "total_cost",
            "condition",
            "raw_description",
            "raw_json",
            "category",
            "categories",
            "aspects",
            "localizedAspects",
            "itemSpecifics",
        )
        if k in listing
    }
    settings = context.get("settings", {})
    correction = listing.get("user_item_correction") or {}
    result = module.score_listing(
        fields,
        copy.deepcopy(context["repair"]),
        resale_research=copy.deepcopy(context["resale"]),
        scoring_rules=copy.deepcopy(context["rules"]),
        min_score_to_alert=settings.get("min_score_to_alert", 70),
        min_profit_to_alert=settings.get("min_profit_to_alert", 75),
        risky_score_range=(
            settings.get("risky_score_min", 35),
            settings.get("risky_score_max", 69.99),
        ),
        forced_model=correction.get("corrected_model"),
        forced_storage_capacity=correction.get("corrected_storage_capacity"),
        forced_issue_type=correction.get("corrected_issue_type"),
        forced_part_cost=correction.get("corrected_part_cost"),
    )
    scored = {**fields, **result.as_item_fields()}
    # Economic eligibility is evaluated independently from today's age/end state;
    # delivery eligibility is also reported using the captured real availability.
    policy_settings = SimpleNamespace(
        **{
            **settings,
            "notification_settings": context.get("notification_settings", {}),
        }
    )
    economic = evaluate_alert_decision(
        {**scored, "item_age_minutes": 0, "availability_status": "active"},
        result,
        policy_settings,
    ).as_dict()
    delivery = evaluate_alert_decision(
        {
            **scored,
            **{
                k: listing[k]
                for k in (
                    "availability_status",
                    "stale",
                    "fresh_for_active_queue",
                    "item_age_minutes",
                    "user_status",
                    "detail_fetch_reason",
                )
                if k in listing
            },
        },
        result,
        policy_settings,
    ).as_dict()
    holds = []
    states = context_states(fields)
    if "contextual_risks" in policies and states["cellular"] == "reported_unusable":
        holds.append(
            "Seller reports unavailable cellular service; ordinary usable-handset resale is unsupported"
        )
    if "contextual_risks" in policies and states["startup"] != "unknown":
        holds.append(
            "Boot loop or unresolved setup is not proof of a working handset; diagnosis and resale require verification"
        )
    if "contextual_risks" in policies and states["power"] == "ambiguous_dead":
        holds.append(
            "Seller says dead without a specific power diagnosis; verify the device state before valuation"
        )
    if "contextual_risks" in policies and states["account_activation"] in {
        "reported_restricted",
        "conflicting",
    }:
        holds.append(
            "Account access/activation unresolved; ordinary usable-handset resale is unsupported"
        )
    if "strict_valuation" in policies:
        source_model = module._model_estimate_source(result.model, context["repair"])
        if source_model and source_model != result.model:
            holds.append(
                "No exact-model pricing; another generation's resale is not an evidence-backed valuation"
            )
        if "model_spec_mismatch" in result.listing_classification_flags:
            holds.append(
                "Reported model/storage specification conflicts; valuation requires verification"
            )
    if "repair_scope" in policies and not result.estimated_parts_cost_available:
        holds.append(
            "At least one required repair lacks a price; known subtotal is not a complete repair estimate"
        )
    if "repair_scope" in policies and asserted(
        normalized(
            str(fields.get("raw_description") or "")
            + " "
            + str(fields.get("title") or "")
        ),
        r"\bglass\s+over\s+(?:one\s+)?(?:rear\s+)?camera\s+is\s+broken\b|\b(?:broken|cracked)\s+(?:rear[ -])?camera\s+(?:glass|cover)\b",
    ):
        holds.append(
            "Camera cover damage has no verified cover repair quote; a camera module price cannot substitute"
        )
    usable_valuation = not holds and result.estimated_profit_available
    if holds:
        for decision in (economic, delivery):
            decision.update(
                eligible=False,
                tier=None,
                blocking_reasons=[
                    *decision["blocking_reasons"],
                    "CANDIDATE_REVIEW_HOLD",
                ],
            )
    reserve = result.risk_buffer
    summary = {
        "score": result.score,
        "status": "review_hold" if holds else result.status,
        "model": result.model,
        "storage": result.storage_capacity,
        "item_type": result.item_type,
        "hard_flags": result.hard_reject_flags,
        "positive_flags": result.positive_flags,
        "risk_flags": result.risk_flags,
        "repair_known_subtotal": result.estimated_parts_cost,
        "repair_estimate_complete": bool(
            result.estimated_parts_cost_available
            and set(result.positive_flags).intersection(
                module.ACTUAL_REPAIR_ISSUE_FLAGS
            )
        ),
        "emitted_parts_available_flag": result.estimated_parts_cost_available,
        "cash_profit": {
            "low": result.profit_low,
            "expected": result.profit_mid,
            "high": result.profit_high,
        }
        if usable_valuation
        else None,
        "modeled_resale": result.resale_mid if usable_valuation else None,
        "risk_reserve": reserve,
        "manual_reason": result.manual_review_reason,
        "economic_eligibility": economic,
        "captured_delivery_eligibility": delivery,
        "context_states": states,
        "description_signals": module.extract_description_signals(fields),
        "valuation_evidence": {
            "source": result.resale_source,
            "confidence": result.resale_confidence,
            "sample_size": result.resale_sample_size,
            "profit_is_confirmed": False,
        },
        "candidate_holds": holds,
    }
    if "explanation_basis" in policies:
        summary["explanation_basis"] = {
            "display": "cash profit before reserve",
            "decision": "cash profit minus risk reserve",
            "risk_adjusted_floor": round(result.profit_low - reserve, 2),
            "risk_adjusted_expected": round(result.profit_mid - reserve, 2),
        }
        summary["manual_reason"] = (
            summary["manual_reason"]
            .replace(
                "Conservative profit is negative",
                "Conservative profit after risk reserve is negative",
            )
            .replace(
                "Only upside case works",
                "Only upside after risk reserve meets the scoring threshold",
            )
        )
    if listing != original:
        raise AssertionError("Replay mutated source evidence")
    return summary


def replay(bundle, *, policies=POLICIES):
    if bundle.get("schema") != 1:
        raise ValueError("Unsupported frozen replay schema")
    before = evidence_hash(bundle)
    context = bundle["context"]
    baseline = isolated_scorer(context["planning"], context.get("scoring_environment"))
    candidate = configure(
        isolated_scorer(context["planning"], context.get("scoring_environment")),
        policies,
    )
    cases = []
    for case in bundle["cases"]:
        listing = case["listing"]
        old = evaluate(baseline, listing, context)
        proposed = evaluate(candidate, listing, context, policies)

        def difference(key):
            return round(proposed[key] - old[key], 2)

        recorded = case.get("recorded_decision", {})
        uncertainties = list(case.get("uncertainties", []))
        uncertainties.append(
            "Seller statements and modeled values are not verified repairs, purchases or realized profit"
        )
        if not listing.get("raw_description"):
            uncertainties.append("Description missing")
        cases.append(
            {
                "item_id": listing["item_id"],
                "finding_keys": case.get("finding_keys", []),
                "evidence_digest": evidence_hash(listing),
                "provenance": case.get("provenance", {}),
                "recorded_decision": recorded,
                "historical_decisions": case.get("historical_decisions", []),
                "current": old,
                "proposed": proposed,
                "repair_subtotal_delta": difference("repair_known_subtotal"),
                "expected_profit_delta": round(
                    proposed["cash_profit"]["expected"]
                    - old["cash_profit"]["expected"],
                    2,
                )
                if proposed["cash_profit"] and old["cash_profit"]
                else None,
                "new_economic_lead": not old["economic_eligibility"]["eligible"]
                and proposed["economic_eligibility"]["eligible"],
                "removed_economic_lead": old["economic_eligibility"]["eligible"]
                and not proposed["economic_eligibility"]["eligible"],
                "uncertainties": uncertainties,
            }
        )
    if evidence_hash(bundle) != before:
        raise AssertionError("Replay mutated frozen bundle")
    return {
        "schema": 1,
        "input_digest": before,
        "policies": list(policies),
        "implementation": source_fingerprints(),
        "counts": {
            "cases": len(cases),
            "new_economic_leads": sum(c["new_economic_lead"] for c in cases),
            "removed_economic_leads": sum(c["removed_economic_lead"] for c in cases),
            "candidate_holds": sum(
                bool(c["proposed"]["candidate_holds"]) for c in cases
            ),
            "proposed_types": dict(Counter(c["proposed"]["item_type"] for c in cases)),
        },
        "caveats": [
            "Candidate policies are not production behavior",
            "Economic leads ignore current age/availability deliberately; captured delivery eligibility is reported separately",
            "Recorded historical decisions may use older source evidence, user settings or scorer versions; this is not claimed as an exact historical reproduction",
            "The matched sample is selected from AI findings and is not a population precision/recall estimate",
        ],
        "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--policy", action="append", choices=POLICIES)
    args = parser.parse_args()
    result = replay(
        json.loads(args.input.read_text(encoding="utf-8")),
        policies=args.policy or POLICIES,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(result["counts"]))


if __name__ == "__main__":
    main()
