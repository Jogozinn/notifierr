from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from backend import scorer
from backend.research_candidates import context_states
from backend.research_replay import replay


@pytest.fixture(scope="module")
def frozen():
    return json.loads(
        Path("tests/fixtures/research_replay_cases.json").read_text(encoding="utf-8")
    )


@pytest.fixture(scope="module")
def compared(frozen):
    return {c["item_id"].split("|")[1]: c for c in replay(frozen)["cases"]}


def test_replay_is_deterministic_and_cannot_mutate_evidence_or_production(frozen):
    original = copy.deepcopy(frozen)
    patterns = copy.deepcopy(scorer.POSITIVE_PATTERNS)
    hard = copy.deepcopy(scorer.HARD_REJECT_PATTERNS)
    first = replay(frozen)
    assert first == replay(frozen)
    assert frozen == original
    assert scorer.POSITIVE_PATTERNS == patterns
    assert scorer.HARD_REJECT_PATTERNS == hard
    assert first["input_digest"] and first["implementation"]["scorer.py"]
    with pytest.raises(ValueError, match="Unknown"):
        replay(frozen, policies=["apply_to_production"])


def test_frozen_fee_environment_ignores_local_overrides_without_mutation(
    frozen, monkeypatch
):
    bundle = copy.deepcopy(frozen)
    bundle["cases"] = bundle["cases"][:2]
    bundle["context"]["scoring_environment"] = {"OUTBOUND_SHIPPING": "17"}
    expected = replay(bundle)
    monkeypatch.setenv("OUTBOUND_SHIPPING", "9999")
    monkeypatch.setenv("SWAPPA_SELLER_FEE_RATE", "0.90")
    assert replay(bundle) == expected
    import os

    assert os.getenv("OUTBOUND_SHIPPING") == "9999"


def test_inventory_terms_do_not_create_faults_in_candidate(compared):
    case = compared["336938953514"]
    assert "motherboard" in case["current"]["hard_flags"]
    assert "motherboard" not in case["proposed"]["hard_flags"]
    assert "screen_display_issue" not in case["proposed"]["positive_flags"]
    assert case["proposed"]["cash_profit"] is None
    assert not case["proposed"]["repair_estimate_complete"]


def test_account_association_is_not_confused_with_carrier_unlock(compared):
    case = compared["307330534193"]
    assert case["current"]["cash_profit"] is not None
    assert (
        case["proposed"]["context_states"]["account_activation"]
        == "reported_restricted"
    )
    assert case["proposed"]["cash_profit"] is None
    assert not case["proposed"]["economic_eligibility"]["eligible"]
    assert (
        context_states(
            {
                "title": "iPhone 13 Network Locked TracFone Only",
                "raw_description": "No iCloud lock",
            }
        )["account_activation"]
        == "reported_clear"
    )


def test_negation_and_smart_apostrophes_are_contextual(compared):
    assert "unlocked" in compared["227658149191"]["current"]["positive_flags"]
    assert "unlocked" not in compared["227658149191"]["proposed"]["positive_flags"]
    case = compared["168921625241"]
    assert "powers_on" in case["current"]["positive_flags"]
    assert "powers_on" not in case["proposed"]["positive_flags"]
    assert "icloud_locked" not in case["proposed"]["hard_flags"]


def test_real_blacklisting_and_no_power_are_retained(compared):
    assert "blacklisted" in compared["377725727579"]["proposed"]["hard_flags"]


def test_omitted_repairs_cost_more_and_unknown_audio_cost_cannot_be_free(compared):
    case = compared["287794064146"]
    assert "charging_port_issue" not in case["current"]["positive_flags"]
    assert "charging_port_issue" in case["proposed"]["positive_flags"]
    assert case["repair_subtotal_delta"] > 0
    audio = compared["840212827600"]["proposed"]
    assert "audio_issue" in audio["positive_flags"]
    assert not audio["repair_estimate_complete"]
    assert audio["cash_profit"] is None


def test_identity_recognition_does_not_invent_missing_prices(compared):
    assert compared["237242573713"]["proposed"]["model"] == "iPhone 16e"
    assert compared["237242573713"]["proposed"]["cash_profit"] is None
    assert compared["147725240970"]["proposed"]["model"] == "iPhone SE 3rd Gen"
    nearest = compared["840212808494"]
    assert nearest["current"]["cash_profit"] is not None
    assert nearest["proposed"]["cash_profit"] is None
    assert any("exact-model" in h for h in nearest["proposed"]["candidate_holds"])


@pytest.mark.parametrize(
    "ident", ["267870319352", "960301267172", "900164209400", "128246885500"]
)
def test_component_lot_and_tool_boundaries(compared, ident):
    assert compared[ident]["proposed"]["item_type"] == "component"
    assert not compared[ident]["proposed"]["economic_eligibility"]["eligible"]


def test_explanation_contradiction_has_an_identified_numeric_basis(frozen):
    bundle = {
        **frozen,
        "cases": [
            c for c in frozen["cases"] if c["listing"]["item_id"] == "v1|840212790921|0"
        ],
    }
    case = replay(bundle, policies=["explanation_basis"])["cases"][0]
    assert case["current"]["cash_profit"]["low"] > 0
    assert case["proposed"]["explanation_basis"]["risk_adjusted_floor"] < 0
    assert "after risk reserve" in case["proposed"]["manual_reason"]
    assert case["expected_profit_delta"] == 0


def test_new_modeled_leads_are_not_claimed_as_current_confirmed_profit(compared):
    for ident in ("267869996644", "336938660573", "336938685911"):
        case = compared[ident]
        assert case["new_economic_lead"]
        assert not case["proposed"]["captured_delivery_eligibility"]["eligible"]
        assert case["uncertainties"]


@pytest.mark.parametrize(
    "title,description,forbidden",
    [
        (
            "iPhone 13 128GB Unlocked Cracked Screen",
            "Complete phone included. No charger or box included. Phone works.",
            "box_only",
        ),
        (
            "iPhone 13 128GB Cracked Screen",
            "The motherboard is damaged. Phone included.",
            None,
        ),
        (
            "iPhone 13 128GB Cracked Screen",
            "No iCloud lock. Powers on. Complete phone included.",
            "icloud_locked",
        ),
        (
            "iPhone 13 128GB Cracked Screen",
            "Activation locked to owner. Complete phone included.",
            None,
        ),
        (
            "iPhone 13 128GB No Power Cracked Back",
            "Does not turn on. No water damage reported. Phone included.",
            None,
        ),
    ],
)
def test_counterexamples_preserve_damage_and_normal_accessory_exclusions(
    frozen, title, description, forbidden
):
    bundle = copy.deepcopy(frozen)
    bundle["cases"] = [
        {
            "listing": {
                "item_id": "synthetic-control",
                "title": title,
                "condition": "Used",
                "raw_description": description,
                "price": 50,
                "shipping": 0,
                "total_cost": 50,
            }
        }
    ]
    case = replay(bundle)["cases"][0]
    if forbidden:
        assert forbidden not in case["proposed"]["hard_flags"]
    else:
        assert not case["proposed"]["economic_eligibility"]["eligible"]


def test_each_candidate_can_be_evaluated_separately(frozen):
    bundle = copy.deepcopy(frozen)
    bundle["cases"] = [
        next(
            c for c in frozen["cases"] if c["listing"]["item_id"] == "v1|840212790921|0"
        )
    ]
    result = replay(bundle, policies=["explanation_basis"])
    case = result["cases"][0]
    assert case["repair_subtotal_delta"] == 0
    assert case["expected_profit_delta"] == 0
    assert result["policies"] == ["explanation_basis"]


@pytest.mark.parametrize(
    "description,blocked",
    [
        ("M”D”M L”O”C”K", True),
        ("No M-D-M lock. Complete phone included.", False),
        ("Dead battery; phone powers on with charger.", False),
        ("Remote management locked.", True),
    ],
)
def test_management_lock_punctuation_and_ambiguous_power_counterexamples(
    frozen, description, blocked
):
    bundle = copy.deepcopy(frozen)
    bundle["cases"] = [
        {
            "listing": {
                "item_id": "punctuation-control",
                "title": "iPhone 13 128GB Cracked Screen",
                "condition": "Used",
                "raw_description": description,
                "price": 30,
                "shipping": 0,
                "total_cost": 30,
            }
        }
    ]
    result = replay(bundle)["cases"][0]["proposed"]
    assert ("mdm_locked" in result["hard_flags"]) == blocked
    if "battery" in description:
        assert result["context_states"]["power"] == "battery_dead_ambiguous"
        assert not any("Seller says dead" in h for h in result["candidate_holds"])


@pytest.mark.parametrize(
    "description,expected_hold",
    [
        ("Wi-Fi device only. Repair will not restore cellular service.", True),
        ("Bloated battery, booting loop issue. Functions unverified.", True),
        ("Phone powers on, but cannot be set up past the startup screen.", True),
        ("The glass over one rear camera is broken.", False),
        ("Factory unlocked. Cellular service works. Supports Wi-Fi 6.", False),
        ("AT&T carrier locked. No iCloud lock. Phone works.", False),
        ("Not Wi-Fi only. No boot loop. No cracked camera glass.", False),
    ],
)
def test_restricted_resale_and_unquoted_repairs_are_holds_not_invented_prices(
    frozen, description, expected_hold
):
    bundle = copy.deepcopy(frozen)
    bundle["cases"] = [
        {
            "listing": {
                "item_id": "resale-restriction-control",
                "title": "iPhone 13 128GB Cracked Screen",
                "raw_description": description,
                "condition": "Used",
                "price": 30,
                "shipping": 0,
                "total_cost": 30,
            }
        }
    ]
    case = replay(bundle, policies=["contextual_risks", "repair_scope"])["cases"][0]
    assert bool(case["proposed"]["candidate_holds"]) == expected_hold
    if expected_hold:
        assert case["proposed"]["cash_profit"] is None
        assert not case["proposed"]["economic_eligibility"]["eligible"]
    if "glass over" in description:
        assert "camera_lens_cracked" in case["proposed"]["positive_flags"]
        assert (
            case["proposed"]["repair_known_subtotal"]
            > case["current"]["repair_known_subtotal"]
        )
    if "No cracked camera glass" in description:
        assert "camera_lens_cracked" not in case["proposed"]["positive_flags"]
