# Full finding validation details — December 12, 2026

Production scoring unchanged. [Method and replay](intelligence-effectiveness-technical-2026-12-12.md).

## eligible_notification_delivery_gap — qualified

The historical delivery gap is real, but is not a current blanket push outage. Stored decisions for 407427568892 were eligible while its delivery attempt recorded push_device_not_subscribed. 366875762953 changed from $340 to $399.99 and lost eligibility; present scores cannot reconstruct its earlier delivery decision. 366877678467 has a sent event. 860228139357 had a review_hourly_limit deferral, which is not a provider failure or proof of eventual display. The natural daily:2026-12-12 push was accepted at 08:01:06 ET, and the owner explicitly confirmed receiving the morning notification. Provider acceptance alone remains insufficient. The selected first post-release day also contains genuine eBay 429 failures/cooldown skips and missing AI review executions; later recovery does not erase them.

Recommendation: Keep event-time decisions, per-channel outcomes and phone receipt distinct. Review deferred delivery against later eligibility before retrying; do not send stale or sold listings. Continue real scheduled monitoring. Production scoring is unchanged.

Regression/counterexamples: Channel retries, expiry recovery and stale/unavailable cancellation remain covered by existing tests. New tests require persisted daily event identity and actual background history, exclude previews/manual reviews, and reject time alone as soak proof.

Listings: v1|407427568892|0, v1|366875762953|0, v1|366877678467|0, v1|860228139357|0

Source: backend/main.py:get_notification_delivery; backend/alerting.py:evaluate_alert_decision; backend/intelligence.py:operational_checkpoints; tests/test_intelligence.py.

## salvage_template_false_motherboard_and_screen — confirmed

Stored enriched input for 336938953514 says SCREEN GLASS GOOD. The localized Type aspect is a long reusable component inventory including Motherboard and Display: LCD Screen, rather than a diagnosed fault. _collect_signal_values flattens that aspect into scoring text. Bare motherboard/logic-board rules trigger hard rejection; the optional damaged suffix on the LCD-screen regex turns a component noun into a repair costing $77.55. The isolated candidate filters only these long Type/Features inventories and requires actual fault language. Clearing unsupported defects does not establish a repairable or profitable handset; it can leave no known repair and unavailable profit.

Recommendation: Review the candidate source-aware fault extraction before any production change. Treat a component inventory as inventory, preserve explicit board damage, and require a reported display fault before assigning screen cost.

Regression/counterexamples: The production-derived fixture reproduces the board/screen false flags; the candidate removes them without inventing a purchase opportunity. Explicit damaged-board and real component controls must remain blocked.

Listings: v1|336938953514|0, v1|267870159817|0, v1|336939073140|0

Source: backend/scorer.py:_collect_signal_values; backend/scorer.py:HARD_REJECT_PATTERNS; backend/scorer.py:POSITIVE_PATTERNS; backend/research_candidates.py:configure; tests/test_research_replay.py:test_inventory_terms_do_not_create_faults_in_candidate.

## board_mention_without_fault — qualified

The seller of 801032348947 explicitly describes a good logic board and charging/booting, while reporting a damaged display, shattered housing, 73% battery health and untested cameras/Face ID. Production matches the bare logic-board noun as a hard risk. That root cause is confirmed. Removing it does not prove the listing was a missed profitable purchase: complete housing repair, other functions and exact resale evidence remain unresolved. A back-glass quote must not stand in for a complete housing repair.

Recommendation: Review fault-aware board matching together with complete repair and valuation holds. Request housing and diagnostic evidence before evaluating acquisition; do not automatically promote the listing after clearing one false flag.

Regression/counterexamples: Retain the real good-board fixture and explicit faulty-board controls. Candidate replay must show cleared board rejection separately from unresolved repair/pricing eligibility.

Listings: v1|801032348947|0

Source: backend/scorer.py:_match_flags; backend/scorer.py:_patterns_from_rules; backend/research_candidates.py:configure; tests/test_research_replay.py.

## negation_and_functionality_signals — confirmed

227658149191 says Not Unlocked but the configured positive unlocked phrase still matches. 168921625241 says can't get it to turn on most of the time; literal configured turn on is positive. 287794126322 contains may not be fully functional; broad functionality extraction supplies affirmative support. Smart apostrophes and short shared negation scopes are not normalized consistently. Positive functionality and hard-risk paths can also disagree, although explicit no-power hard gates still prevent delivery. The candidate normalizes apostrophes and guards selected assertions; real blacklist evidence in 377725727579 remains blocked.

Recommendation: Review a narrow, tested assertion/negation layer. Keep unknown, contradictory and intermittent states explicit; a working subsystem or boot screen does not prove a fully working phone. Do not delete genuine ESN, water or power restrictions.

Regression/counterexamples: Production-derived negation cases plus synthetic no-power, no-iCloud-lock, excluded-accessory, punctuated MDM, negated MDM and genuine blacklist counterexamples pass in isolation.

Listings: v1|227658149191|0, v1|168921625241|0, v1|287794126322|0, v1|377725727579|0

Source: backend/scorer.py:_functionality_signals; backend/scorer.py:_match_flags; backend/research_candidates.py:asserted; tests/test_research_replay.py.

## cracked_glass_terminology_missed — qualified

Production phrase patterns miss damaged display, cracked LCD and some front/back-glass word order, while recognizing other cracked-screen forms. Identical-input replay can add priceable repairs for several cases, creating modeled economic review leads, not confirmed profits. Their captured age/availability and missing description, activation and diagnostic evidence remain material. Fresh 880201036680 says buggy touch screen; that ambiguity is not automatically treated as a quoted screen replacement. Descriptions missing from the fresh examples prevent confirmation of repairability.

Recommendation: Review the narrow damage-phrase candidate separately from valuation/eligibility. Investigate ambiguous touch faults before choosing a repair. Keep historical leads separate from available opportunities and verify all additional repairs.

Regression/counterexamples: Replay current and candidate against the same stored input and baseline prices. Retain the three original damaged-display/LCD controls and preserve actual delivery gates. Bare LCD inventory must not become display damage.

Listings: v1|267869996644|0, v1|336938660573|0, v1|336938685911|0, v1|336939881563|0, v1|117566744565|0, v1|880201036680|0

Source: backend/scorer.py:POSITIVE_PATTERNS; backend/research_candidates.py:configure; backend/research_replay.py:evaluate; tests/test_research_replay.py.

## unpriced_additional_defects — confirmed

287794064146 explicitly reports a charging port that does not work, but only back glass was costed. 840212827600 reports bad audio/no sound in addition to battery service, with no audio quote. New sent 366877678467 explicitly reports a bloated battery and booting loop; its $34.95 parts subtotal and $154.18 expected cash model omit diagnosis of that state. 168923197586 reports broken glass over a rear camera and inability to set up past startup, beyond screen/back glass. These are unpriced conditions, not measured realized losses. Existing parts functions already return unavailable when a recognized required cost is absent; the primary demonstrated defect is omitted or misinterpreted requirements, not a proven generic partial-fallback bug.

Recommendation: Review isolated repair phrase additions and incomplete-repair holds first. Keep known subtotals visible, but withhold complete profit when required repair/diagnosis is unquoted. Use the existing lens-cover cost only as a candidate assumption for camera-cover glass; do not infer that boot loops are fixed by a battery.

Regression/counterexamples: Candidate tests cover port wording, missing audio price, boot-loop and unresolved-setup holds, camera-cover wording and its existing lens-cover cost, normal carrier locks and negated faults. Full-housing and unknown touch repairs remain explicit review limitations.

Listings: v1|287794064146|0, v1|840212827600|0, v1|366877678467|0, v1|168923197586|0, v1|860227924333|0

Source: backend/scorer.py:_estimate_parts_cost; backend/scorer.py:_estimate_parts_cost_from_nearest_models; backend/research_candidates.py:configure; backend/research_replay.py:evaluate; tests/test_research_replay.py.

## component_and_lot_boundary — qualified

Box-only 267870319352 and OEM service tools 128246885500 enter ambiguous rather than explicit component classification. Additional lot forms include lot(2), a prefix (4) Apple iPhone, and a title joining two iPhones. The candidate improves those semantic boundaries. Many were already ineligible, so relabeling is not evidence of an incorrectly delivered accessory alert. Fresh two-phone lot 267870949845 and housing shell 820472164810 are correctly blocked controls. The case/charging-station/mount examples need further narrow noun patterns; the candidate does not claim complete accessory coverage.

Recommendation: Review explicit box, service-tool and multi-phone patterns while preserving normal no-charger/no-box exclusions for genuine handset sales. Keep unresolved accessory nouns in the research backlog instead of claiming universal coverage.

Regression/counterexamples: Real component, lot and tool controls plus genuine handset accessory-exclusion counterexamples pass. Compare eligibility as well as labels; classification-only changes must not be reported as new profits.

Listings: v1|267870319352|0, v1|128246885500|0, v1|960301267172|0, v1|840212596079|0, v1|128246667341|0, v1|900164209400|0, v1|267870949845|0, v1|820472164810|0

Source: backend/scorer.py:NOT_PHONE_PATTERNS; backend/scorer.py:classify_whole_phone_listing; backend/research_candidates.py:configure; tests/test_research_replay.py.

## model_storage_coverage_and_mismatch — qualified

iPhone 16e is absent from the alias set, and SE (3rd Gen) does not match the existing whitespace-only form. Candidate recognition does not create missing resale/parts data. iPhone 13/64GB already receives model_spec_mismatch, so this is not wholly missing mismatch detection; review routing and valuation need separation. The current title of 227657785245 differs from its older trace (17 versus 17e), which is changed source evidence, not proof of nondeterministic parsing or who changed it. Fresh 1228GGB is malformed and 128G is an unsupported abbreviation; the candidate intentionally does not guess these capacities. Carrier restriction in 880201032418 requires independent verification.

Recommendation: Review bounded aliases and parenthesized SE generation recognition. Keep malformed or unsupported storage unknown, and block ordinary valuation of contradictory specifications until verified. Do not invent e-model pricing from another generation.

Regression/counterexamples: Real 16e, parenthesized SE and impossible model/storage fixtures pass with pricing held where unsupported. Source and historical trace titles remain separately retained. Further 128G and malformed-capacity counterexamples are pending a separate proposal.

Listings: v1|237242573713|0, v1|147725240970|0, v1|880191053692|0, v1|227657785245|0, v1|860227930986|0, v1|860227991661|0, v1|880201032418|0

Source: backend/scorer.py:KNOWN_MODEL_ALIASES; backend/scorer.py:_model_pattern; backend/scorer.py:STORAGE_PATTERN; backend/scorer.py:detect_storage; backend/research_candidates.py:configure; tests/test_research_replay.py.

## pricing_confidence_and_stale_reasons — qualified

The alleged stale negative-profit contradiction is reproduced as two numeric bases, not established stale data: 840212790921 has $80.66 cash floor minus $90 reserve = -$9.34 decision floor; 820472183418 has $71.96 minus $100 = -$28.04. Explanation-only replay changes wording and no dollars. 860226228187 does not currently carry the alleged negative-floor reason. Missing exact iPhone 11 Pro Max pricing makes _model_estimate_source select 13 Pro Max, yielding a $454 ordinary resale midpoint for 840212808494; this is a real weak fallback, not exact-model evidence. For 860228084006, $461 is explicitly the stored 512GB average sale and $424 the average list; scorer correctly reads the sale midpoint, while the guide's own inconsistent high cap/provenance and sample_size=0 remain unverified. Decision confidence is not sold-comparable confidence. 960304079902 correctly leaves profit unavailable for missing Face ID cost.

Recommendation: Review explicit cash-versus-reserve explanation and a separately gated exact-model valuation policy. Validate resale guide provenance before changing dollar baselines; do not replace the sale value with the list value without evidence. No confirmed profitability is claimed.

Regression/counterexamples: Explanation-only policy preserves all dollar values and eligibility. Strict-valuation policy exposes withheld coverage separately; normal exact-model and missing Face ID cost remain controls. Candidate output reports resale source/confidence/sample count and never marks profit confirmed.

Listings: v1|840212790921|0, v1|860226228187|0, v1|840212808494|0, v1|820472183418|0, v1|860228084006|0, v1|960304079902|0

Source: backend/scorer.py:_model_estimate_source; backend/scorer.py:_resale_estimate; backend/scorer.py:_profit_range; backend/scorer.py:score_listing; backend/profitability.py:calculate_cash_profit; backend/research_replay.py:evaluate; tests/test_research_replay.py.

## esn_carrier_and_activation_context — confirmed

307330534193 explicitly remains associated with a previous owner's Apple account and cannot activate/access normally, but production misses the account-association phrasing and models normal handset resale. 168923197585 is a stronger fresh case: the full stored seller description says Wi-Fi device only, no calls/text/data on any carrier, and repair will not restore cellular service. Cycle 9910 records no corresponding hard risk, $284 ordinary resale, $43.95 parts and $55.83 expected cash profit, eligible PROFITABLE; the research execution includes a sent event. This proves a classification/valuation mismatch, not an independently verified cause such as blacklist or a specific unlockability state. Carrier lock, bad ESN and account activation remain separate facts. Genuine blacklist control 377725727579 stays blocked.

Recommendation: Prioritize review of account-access and explicitly unusable cellular-state holds before broader optimization. Require restriction-specific resale evidence or verified restoration rather than applying normal unlocked-handset resale. Do not infer bad ESN merely from carrier lock or check-ESN wording.

Regression/counterexamples: Real account-association case plus Wi-Fi-only, normal cellular service, ordinary carrier-lock/no-iCloud-lock and genuine blacklist counterexamples pass in the isolated path. No production behavioral change is authorized by these annotations.

Listings: v1|307330534193|0, v1|168923197585|0, v1|860228100326|0, v1|377725727579|0

Source: backend/scorer.py:_has_explicit_activation_lock; backend/main.py:_carrier_status; backend/research_candidates.py:context_states; backend/research_replay.py:evaluate; tests/test_research_replay.py.

## search_attribution_and_coverage — qualified

Zero attributed new items is not proof of a useless query: first-discovery attribution depends on order, capped results and repeated observations. The implementation already rotates public model/repair queries four per cycle, while the previous six-keyword research summary omitted those names. The new retained-result overlap export includes configured and public rotating queries, scoped through the owner's item states. At the first 15:45 ET export it observed 522 owner-associated listing IDs without truncation: back-glass query 33 observed/28 observed only there, battery 36/26, iPhone 13 for repair 31/23 and iPhone 14 for repair 34/27. Those query-only observations are not new-marketplace recall or a causal search-removal experiment. Unequal time windows and 25-result caps cannot establish a market trend.

Recommendation: Keep the targeted searches and use observed overlap to design a future controlled search-coverage comparison. Prioritize fresh seller terminology and restriction-aware opportunities, preserve negative controls, and avoid treating first-attribution counts as marginal recall.

Regression/counterexamples: Owner-scoped overlap tests cover duplicate query hits, shared/public rotation and exclusion of other users' private queries. Export documents retained-result caps and truncation; no additional eBay requests or production search changes occur.

Listings: v1|117566744565|0, v1|128247904596|0, v1|257895899766|0

Source: backend/intelligence.py:search_research_context; backend/intelligence.py:build_snapshot; backend/main.py:_rotating_system_searches; tests/test_intelligence.py.

## obfuscated_mdm_and_dead_wording — qualified

820472409145 spells MDM and LOCK using smart quotes between letters. Literal production matching misses that risk, although other gates already block the listing. The narrow candidate joins separators only within the words mdm and lock, with negation controls. Dead in 960304017707 is newly present in current stored title but absent from an earlier trace; it is ambiguous and is not automatically a diagnosed motherboard failure. Explicit Remote Management Locked 147726430480 and Does Not Power On 168922830050 are already hard blocked. The latter's raw powers_on functionality signal can contradict the hard gate, but it did not create an accepted alert. Explicit no-power 920234312382 remains a control.

Recommendation: Review targeted MDM deobfuscation and an uncertain-power hold. Preserve battery-dead and dead-display distinctions, negated-management-lock claims and explicit hard-risk controls. Do not treat a changed title as parser nondeterminism.

Regression/counterexamples: Quoted MDM/LOCK, ordinary remote-management lock, no M-D-M lock, dead battery with working charger and explicit no-power counterexamples pass. Candidate ambiguity is recorded without invented repair prices or confirmed profit.

Listings: v1|820472409145|0, v1|960304017707|0, v1|147726430480|0, v1|168922830050|0, v1|920234312382|0

Source: backend/scorer.py:HARD_REJECT_PATTERNS; backend/scorer.py:_functionality_signals; backend/research_candidates.py:normalized; backend/research_candidates.py:context_states; tests/test_research_replay.py.

