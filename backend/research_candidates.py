"""Review-only scoring proposals. Never imported by the production scoring path.

Each replay owns fresh scorer modules; no monkeypatching of backend.scorer, live
settings, pricing files, environment, or databases is permitted here.
"""

from __future__ import annotations

import copy
import importlib.util
import re
import sys
import uuid
from pathlib import Path
from types import SimpleNamespace

SCORING_ENVIRONMENT_KEYS = (
    "SWAPPA_SELLER_FEE_RATE",
    "SWAPPA_BUYER_FEE_RATE",
    "SWAPPA_PAYPAL_RATE",
    "SWAPPA_PAYPAL_FIXED",
    "RESALE_BUYER_TAX_RATE",
    "OUTBOUND_SHIPPING",
)

POLICIES = (
    "contextual_risks",
    "repair_scope",
    "component_scope",
    "model_identity",
    "strict_valuation",
    "explanation_basis",
)


def isolated_scorer(planning, environment=None):
    name = "backend._replay_" + uuid.uuid4().hex
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name("scorer.py")
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
    module.planning_settings = lambda: copy.deepcopy(planning)
    frozen_environment = copy.deepcopy(environment or {})
    module.os = SimpleNamespace(
        getenv=lambda key, default=None: (
            frozen_environment.get(key)
            if frozen_environment.get(key) is not None
            else default
        )
    )
    return module


def normalized(text):
    value = re.sub(
        r"\s+", " ", str(text or "").lower().replace("’", "'").replace("‘", "'")
    )
    for word in ("mdm", "lock"):
        separated = r"[\s\"“”'._-]+".join(word)
        value = re.sub(r"\b" + separated + r"\b", word, value)
    return value


def asserted(text, pattern):
    """Small, explicit negation scope, with contradictory claims left uncertain."""
    for match in re.finditer(pattern, text, re.I):
        before = text[max(0, match.start() - 38) : match.start()]
        after = text[match.end() : match.end() + 40]
        if re.search(
            r"\b(?:not|never|no|without|cannot|can't|won't|isn't|doesn't)(?:\s+(?:be|been|being|fully|really|always|usually|sure|if|it|get|to)){0,4}\s*$",
            before,
        ):
            continue
        if re.match(
            r"\s+(?:(?:is|was)\s+)?(?:unknown|unverified|untested|not\s+(?:working|functional|tested))\b",
            after,
        ):
            continue
        return True
    return False


def context_states(listing):
    # Only actual seller language and targeted status aspects, not arbitrary inventory.
    text = normalized(
        str(listing.get("title", "")) + " . " + str(listing.get("raw_description", ""))
    )
    restricted = bool(
        re.search(
            r"(?:associated|linked|tied).{0,80}(?:previous|original|owner|apple).{0,35}(?:account|id)|"
            r"(?:cannot|can't|won't|unable\s+to).{0,12}(?:be\s+)?activat|"
            r"\b(?:icloud|activation|apple\s*id)\s+locked\b|\blocked\s+to\s+owner\b",
            text,
        )
    )
    clear = bool(
        re.search(
            r"\b(?:no\s+(?:carrier\s+or\s+)?icloud\s+lock|icloud\s+(?:is\s+)?not\s+locked|icloud\s+(?:off|removed)|find\s+my\s+(?:is\s+)?off)\b",
            text,
        )
    )
    # A negated locked phrase is not a positive restriction by itself.
    clean = re.sub(
        r"\b(?:not|no)\s+(?:icloud|activation|apple\s*id)\s+lock(?:ed)?\b", " ", text
    )
    if clean != text:
        restricted = bool(
            re.search(
                r"(?:associated|linked|tied).{0,80}(?:account|id)|(?:cannot|can't|won't|unable\s+to).{0,12}(?:be\s+)?activat|\blocked\s+to\s+owner\b",
                clean,
            )
        )
    carrier_locked = bool(
        re.search(
            r"\bnot\s+unlocked\b|\b(?:carrier|network)\s+locked\b|\b(?:tracfone|at&t|verizon|sprint|boost)\s+only\b",
            text,
        )
    )
    carrier_clear = asserted(text, r"\b(?:factory\s+|carrier\s+)?unlocked\b")
    esn_bad = asserted(text, r"\b(?:bad\s+esn|black\s*listed)\b")
    esn_clear = asserted(text, r"\bclean\s+(?:es\.?n|imei)\b")
    esn_check = bool(re.search(r"\bcheck\s+(?:es\.?n|imei)\b", text))
    return {
        "cellular": "reported_unusable"
        if asserted(
            text,
            r"\bwi[ -]?fi\s+(?:device\s+)?only\b|\b(?:cannot|can't)\s+be\s+used\s+for\s+cellular\s+service\b|\bwill\s+not\s+work\s+for\s+calls",
        )
        else "unknown",
        "startup": "boot_loop_reported"
        if asserted(text, r"\bboot(?:ing)?[ -]+loop\b")
        else "setup_unresolved"
        if re.search(
            r"\bcannot\s+be\s+set\s+up\s+past\s+the\s+startup\s+screen\b", text
        )
        else "unknown",
        "account_activation": "conflicting"
        if restricted and clear
        else "reported_restricted"
        if restricted
        else "reported_clear"
        if clear
        else "unknown",
        "carrier": "conflicting"
        if carrier_locked and carrier_clear
        else "reported_locked"
        if carrier_locked
        else "reported_unlocked"
        if carrier_clear
        else "unknown",
        "esn": "conflicting"
        if esn_clear and (esn_bad or esn_check)
        else "reported_bad"
        if esn_bad
        else "verification_required"
        if esn_check
        else "reported_clear"
        if esn_clear
        else "unknown",
        "power": "explicit_no_power"
        if re.search(r"\bno\s+power\b|\bdoes\s+not\s+power\s+on\b", text)
        else "battery_dead_ambiguous"
        if re.search(r"\bdead\s+battery\b|\bbattery\s+(?:is\s+)?dead\b", text)
        else "component_dead"
        if re.search(r"\bdead\s+(?:screen|display|lcd|oled)\b", text)
        else "ambiguous_dead"
        if re.search(r"\bdead\b", text)
        else "unknown",
    }


def configure(module, policies):
    policies = set(policies)
    if not policies.issubset(POLICIES):
        raise ValueError("Unknown candidate policy")
    if "contextual_risks" in policies:
        original_normalize = module._normalize
        module._normalize = lambda text: original_normalize(normalized(text))
        original_collect = module._collect_signal_values

        def collect(value, parent_key=""):
            if isinstance(value, dict) and str(value.get("name", "")).lower() in {
                "type",
                "features",
            }:
                contents = str(value.get("value", ""))
                if contents.count(",") >= 4 and re.search(
                    r"motherboard|charging port", contents, re.I
                ):
                    return []
            return original_collect(value, parent_key)

        module._collect_signal_values = collect
        original_patterns = module._patterns_from_rules

        def patterns(rules, key, defaults):
            result = original_patterns(rules, key, defaults)
            if key == "hard_reject_keywords":
                for flag, noun in (
                    ("logic_board", r"logic\s+board"),
                    ("motherboard", r"mother\s*board"),
                ):
                    result[flag] = (
                        rf"\b{noun}\s+(?:is\s+)?(?:bad|broken|damaged|faulty|dead|issue|problem)\b|\b(?:bad|broken|damaged|faulty|dead)\s+{noun}\b"
                    )
            return result

        module._patterns_from_rules = patterns
        original_match = module._match_flags
        guarded = {
            "unlocked",
            "powers_on",
            "clean_imei",
            "face_id_works",
            "proof_tested",
            "proof_display_works",
            "proof_touch_works",
            "water_damage",
            "blacklisted",
            "bad_esn",
            "mdm_locked",
            "camera_lens_cracked",
        }
        module._match_flags = lambda text, patterns: [
            f
            for f in original_match(text, patterns)
            if f not in guarded or asserted(text, patterns[f])
        ]
        original_functionality = module._functionality_signals

        def functionality(text):
            text = re.sub(
                r"\b(?:not|never|cannot\s+be\s+assumed|can't\s+be\s+assumed)\s+(?:fully\s+)?functional\b",
                "unverified condition",
                text,
            )
            found = original_functionality(text)
            scopes = {
                "powers_on": r"\bpowers?\s+on\b",
                "boots": r"\bboots?\b",
                "phone_works": r"\b(?:phone|device)\s+works\b",
                "fully_functional": r"\bfully\s+functional\b",
            }
            return [
                flag
                for flag in found
                if flag not in scopes or asserted(text, scopes[flag])
            ]

        module._functionality_signals = functionality
        original_activation = module._has_explicit_activation_lock

        def activation(text):
            text = re.sub(
                r"\bno\s+carrier\s+or\s+icloud\s+lock\b|\bicloud\s+(?:is\s+)?not\s+locked\b",
                "seller reports icloud off",
                text,
            )
            return original_activation(text)

        module._has_explicit_activation_lock = activation
        original_clear = module._has_seller_reported_icloud_clear
        module._has_seller_reported_icloud_clear = lambda text: (
            original_clear(text)
            or bool(re.search(r"\bno\s+carrier\s+or\s+icloud\s+lock\b", text))
        )
    if "repair_scope" in policies:
        extra = {
            "cracked_screen": r"\b(?:cracked|shattered|smashed)\s+(?:front\s+(?:glass|screen)|screen\s+glass)\b|\bfront\s+(?:glass|screen)\s+(?:is\s+)?(?:cracked|shattered|smashed)\b",
            "screen_display_issue": r"\b(?:cracked|damaged|broken)\s+(?:lcd|display)\b",
            "back_glass_cracked": r"\b(?:shattered|smashed|cracked)\s+(?:back|rear)(?:\s+glass)?\b|\b(?:back|rear)(?:\s+glass)?\s+(?:is\s+)?(?:shattered|smashed)\b",
            "charging_port_issue": r"\b(?:charging|charge)\s+port\s+(?:does\s+not|doesn't|will\s+not|won't)\s+(?:work|charge)\b|\bbad\s+(?:charging|charge)\s+port\b",
            "bad_battery": r"\bbattery.{0,22}(?:significantly\s+degraded|degraded|needs?\s+(?:a\s+)?replacement)\b|\b(?:battery\s*health|bh)\s*[:=]?\s*(?:[0-6]?\d|7\d)\s*%\b",
            "camera_fault": r"\bcamera.{0,20}(?:cloudy|focus\s+(?:issue|trouble)|not\s+focus)\b",
            "camera_lens_cracked": r"\bglass\s+over\s+(?:one\s+)?(?:rear\s+)?camera\s+is\s+broken\b|\b(?:broken|cracked)\s+(?:rear[ -])?camera\s+(?:glass|cover)\b",
            "audio_issue": r"\bbad\s+audio\b|\b(?:speaker|earpiece)\s+(?:not\s+working|broken)\b",
        }
        module.POSITIVE_PATTERNS = {
            **module.POSITIVE_PATTERNS,
            **{
                k: module.POSITIVE_PATTERNS.get(k, "(?!)") + "|" + v
                for k, v in extra.items()
            },
        }
        # Bare inventory phrases do not describe a faulty screen.
        module.POSITIVE_PATTERNS["screen_display_issue"] = module.POSITIVE_PATTERNS[
            "screen_display_issue"
        ].replace(r"lcd\s+screen(?:\s+damaged)?", r"lcd\s+screen\s+damaged")
        module.ACTUAL_REPAIR_ISSUE_FLAGS = module.ACTUAL_REPAIR_ISSUE_FLAGS | {
            "audio_issue"
        }
        module.ISSUE_COST_KEYS = {
            **module.ISSUE_COST_KEYS,
            "audio_issue": ("parts.audio", "audio_cost"),
        }
        original_fallback = module._estimate_parts_cost_from_nearest_models

        def fallback(model, values, flags, **kwargs):
            active = (
                [module._issue_flag_from_override(kwargs["forced_issue_type"])]
                if kwargs.get("forced_issue_type")
                else flags
            )
            generation = module._iphone_generation(model)
            for flag in active:
                if flag not in module.ISSUE_COST_KEYS:
                    continue
                eligible = [
                    v
                    for k, v in values.items()
                    if module._iphone_generation(k) is not None
                    and generation is not None
                    and abs(module._iphone_generation(k) - generation) <= 2
                ]
                if not any(
                    (module._estimate_cost(v, module.ISSUE_COST_KEYS[flag]) or 0) > 0
                    for v in eligible
                ):
                    return 0.0, []
            return original_fallback(model, values, flags, **kwargs)

        module._estimate_parts_cost_from_nearest_models = fallback
    if "component_scope" in policies:
        module.NOT_PHONE_PATTERNS = {
            **module.NOT_PHONE_PATTERNS,
            "box_only": r"\bbox\s+only\b|\bempty\s+box\b",
            "service_tool_not_phone": r"\bglass\s+removal\s+tool\s+for\b|\bsupport\s+frame\s+for\s+iphone\b|\boem\s+service\s+tools?\b",
            "battery_case_not_phone": r"\b(?:smart\s+)?battery\s+case\b",
            "lot_not_single_phone": module.NOT_PHONE_PATTERNS["lot_not_single_phone"]
            + r"|\blot\s*\(?\s*\d+\)?\b|\b(?:two|three|four|five)\s+(?:smartphones?|iphones?)\b"
            + r"|^\s*\([2-9]\)\s*(?:apple\s+)?iphone\b|\biphone\s*\d+.{0,60}&\s*(?:apple\s+)?iphone\b",
        }
    if "model_identity" in policies:
        module.KNOWN_MODEL_ALIASES = (
            *module.KNOWN_MODEL_ALIASES,
            "iPhone 16e",
            "iPhone 17e",
        )
        original_model_pattern = module._model_pattern

        def model_pattern(model):
            if model in {"iPhone SE 3rd Gen", "iPhone SE 2nd Gen"}:
                ordinal = "3rd" if "3rd" in model else "2nd"
                return rf"\biphone\s*se\s*\(?\s*{ordinal}\s*gen(?:eration)?\b"
            return original_model_pattern(model)

        module._model_pattern = model_pattern
    return module
