# Intelligence effectiveness — technical validation, December 12, 2026

Owner-authorized engineering validation of all 12 journal findings. This is not a scheduled AI execution or approval to change scoring. Production scorer, pricing, thresholds and search behavior remain unchanged. Original model evidence is retained. Qualified findings preserve the supported part and reject overreach.

## Evidence and method

Production capture: **2026-12-12T15:52:36.100502-05:00**. All **134** referenced/control listings exported, none unavailable or deferred; up to ten owner-filtered historical traces each. The export freezes descriptions, raw aspects, actual per-user rules/pricing/settings, planning values and allow-listed non-secret fee overrides. No live eBay request was made for replay. Separate scorer modules prevent production module/environment mutation; local fee overrides cannot change frozen evaluation.

Input SHA-256: 771e9259e04911b21b0e300dc4715f7b14e65b65d4f8ce92ab769042fbd17e14.

Current recalculation matches captured expected cash profit for **50/50** priceable records. This checks current inputs, not exact reproduction of older traces with different source/settings. The selected cohort does not establish population precision/recall. Seller claims, estimated repairs and modeled resale never prove realized profit.

Frozen source: audit/intelligence/replay-frozen-production-final-20261212.json. Complete source, historical decisions, per-case/per-policy flags, costs, profits, eligibility reasons, uncertainties and code fingerprints: audit/intelligence/validated-replay-*-20261212.json. These local artifacts are ignored by Git; preserve them for other tools. [All-case comparison](intelligence-replay-comparison-2026-12-12.md) is tracked. Engineering annotations are also saved in the production journal.

## Isolated proposal comparisons

Economic eligibility deliberately ignores age/availability to expose historical leads; captured delivery eligibility retains those gates. New leads are unconfirmed; removed leads can mean missing evidence, not proven unprofitability. Policy rows overlap and must not be added. Known repair subtotals are separate from complete estimates. Candidate holds withhold ordinary profit rather than invent prices.

| Isolated policy | New modeled leads | Removed modeled leads | Holds |
| --- | ---: | ---: | ---: |
| contextual_risks | 0 | 8 | 14 |
| repair_scope | 4 | 2 | 7 |
| component_scope | 0 | 0 | 0 |
| model_identity | 0 | 0 | 0 |
| strict_valuation | 0 | 12 | 29 |
| explanation_basis | 0 | 0 | 0 |
| combined | 4 | 18 | 38 |

- [267869996644](https://www.ebay.com/itm/267869996644): repair subtotal USD 46.80; modeled cash floor/expected/upside 3.49/27.77/52.06. Captured candidate delivery eligible: False.
- [336938660573](https://www.ebay.com/itm/336938660573): repair subtotal USD 103.00; modeled cash floor/expected/upside 56.44/141.44/222.44. Captured candidate delivery eligible: False.
- [336938685911](https://www.ebay.com/itm/336938685911): repair subtotal USD 85.00; modeled cash floor/expected/upside 60.06/109.57/159.07. Captured candidate delivery eligible: False.
- [336939881563](https://www.ebay.com/itm/336939881563): repair subtotal USD 95.00; modeled cash floor/expected/upside 154.00/208.18/256.35. Captured candidate delivery eligible: True.

Only 336939881563 was candidate-delivery-eligible at capture: a 15 Pro Max 256GB T-Mobile listing with missing description and unverified activation. The other three are stale. No candidate deal alert was dispatched and no profit is confirmed.

## Finding validation

Full regression proposals, listing controls and source references: [validation details](intelligence-validation-details-2026-12-12.md).

### eligible_notification_delivery_gap — qualified

The historical delivery gap is real, but is not a current blanket push outage. Stored decisions for 407427568892 were eligible while its delivery attempt recorded push_device_not_subscribed. 366875762953 changed from $340 to $399.99 and lost eligibility; present scores cannot reconstruct its earlier delivery decision. 366877678467 has a sent event. 860228139357 had a review_hourly_limit deferral, which is not a provider failure or proof of eventual display. The natural daily:2026-12-12 push was accepted at 08:01:06 ET, and the owner explicitly confirmed receiving the morning notification. Provider acceptance alone remains insufficient. The selected first post-release day also contains genuine eBay 429 failures/cooldown skips and missing AI review executions; later recovery does not erase them.

Review action: Keep event-time decisions, per-channel outcomes and phone receipt distinct. Review deferred delivery against later eligibility before retrying; do not send stale or sold listings. Continue real scheduled monitoring. Production scoring is unchanged.

### salvage_template_false_motherboard_and_screen — confirmed

Stored enriched input for 336938953514 says SCREEN GLASS GOOD. The localized Type aspect is a long reusable component inventory including Motherboard and Display: LCD Screen, rather than a diagnosed fault. _collect_signal_values flattens that aspect into scoring text. Bare motherboard/logic-board rules trigger hard rejection; the optional damaged suffix on the LCD-screen regex turns a component noun into a repair costing $77.55. The isolated candidate filters only these long Type/Features inventories and requires actual fault language. Clearing unsupported defects does not establish a repairable or profitable handset; it can leave no known repair and unavailable profit.

Review action: Review the candidate source-aware fault extraction before any production change. Treat a component inventory as inventory, preserve explicit board damage, and require a reported display fault before assigning screen cost.

### board_mention_without_fault — qualified

The seller of 801032348947 explicitly describes a good logic board and charging/booting, while reporting a damaged display, shattered housing, 73% battery health and untested cameras/Face ID. Production matches the bare logic-board noun as a hard risk. That root cause is confirmed. Removing it does not prove the listing was a missed profitable purchase: complete housing repair, other functions and exact resale evidence remain unresolved. A back-glass quote must not stand in for a complete housing repair.

Review action: Review fault-aware board matching together with complete repair and valuation holds. Request housing and diagnostic evidence before evaluating acquisition; do not automatically promote the listing after clearing one false flag.

### negation_and_functionality_signals — confirmed

227658149191 says Not Unlocked but the configured positive unlocked phrase still matches. 168921625241 says can't get it to turn on most of the time; literal configured turn on is positive. 287794126322 contains may not be fully functional; broad functionality extraction supplies affirmative support. Smart apostrophes and short shared negation scopes are not normalized consistently. Positive functionality and hard-risk paths can also disagree, although explicit no-power hard gates still prevent delivery. The candidate normalizes apostrophes and guards selected assertions; real blacklist evidence in 377725727579 remains blocked.

Review action: Review a narrow, tested assertion/negation layer. Keep unknown, contradictory and intermittent states explicit; a working subsystem or boot screen does not prove a fully working phone. Do not delete genuine ESN, water or power restrictions.

### cracked_glass_terminology_missed — qualified

Production phrase patterns miss damaged display, cracked LCD and some front/back-glass word order, while recognizing other cracked-screen forms. Identical-input replay can add priceable repairs for several cases, creating modeled economic review leads, not confirmed profits. Their captured age/availability and missing description, activation and diagnostic evidence remain material. Fresh 880201036680 says buggy touch screen; that ambiguity is not automatically treated as a quoted screen replacement. Descriptions missing from the fresh examples prevent confirmation of repairability.

Review action: Review the narrow damage-phrase candidate separately from valuation/eligibility. Investigate ambiguous touch faults before choosing a repair. Keep historical leads separate from available opportunities and verify all additional repairs.

### unpriced_additional_defects — confirmed

287794064146 explicitly reports a charging port that does not work, but only back glass was costed. 840212827600 reports bad audio/no sound in addition to battery service, with no audio quote. New sent 366877678467 explicitly reports a bloated battery and booting loop; its $34.95 parts subtotal and $154.18 expected cash model omit diagnosis of that state. 168923197586 reports broken glass over a rear camera and inability to set up past startup, beyond screen/back glass. These are unpriced conditions, not measured realized losses. Existing parts functions already return unavailable when a recognized required cost is absent; the primary demonstrated defect is omitted or misinterpreted requirements, not a proven generic partial-fallback bug.

Review action: Review isolated repair phrase additions and incomplete-repair holds first. Keep known subtotals visible, but withhold complete profit when required repair/diagnosis is unquoted. Use the existing lens-cover cost only as a candidate assumption for camera-cover glass; do not infer that boot loops are fixed by a battery.

### component_and_lot_boundary — qualified

Box-only 267870319352 and OEM service tools 128246885500 enter ambiguous rather than explicit component classification. Additional lot forms include lot(2), a prefix (4) Apple iPhone, and a title joining two iPhones. The candidate improves those semantic boundaries. Many were already ineligible, so relabeling is not evidence of an incorrectly delivered accessory alert. Fresh two-phone lot 267870949845 and housing shell 820472164810 are correctly blocked controls. The case/charging-station/mount examples need further narrow noun patterns; the candidate does not claim complete accessory coverage.

Review action: Review explicit box, service-tool and multi-phone patterns while preserving normal no-charger/no-box exclusions for genuine handset sales. Keep unresolved accessory nouns in the research backlog instead of claiming universal coverage.

### model_storage_coverage_and_mismatch — qualified

iPhone 16e is absent from the alias set, and SE (3rd Gen) does not match the existing whitespace-only form. Candidate recognition does not create missing resale/parts data. iPhone 13/64GB already receives model_spec_mismatch, so this is not wholly missing mismatch detection; review routing and valuation need separation. The current title of 227657785245 differs from its older trace (17 versus 17e), which is changed source evidence, not proof of nondeterministic parsing or who changed it. Fresh 1228GGB is malformed and 128G is an unsupported abbreviation; the candidate intentionally does not guess these capacities. Carrier restriction in 880201032418 requires independent verification.

Review action: Review bounded aliases and parenthesized SE generation recognition. Keep malformed or unsupported storage unknown, and block ordinary valuation of contradictory specifications until verified. Do not invent e-model pricing from another generation.

### pricing_confidence_and_stale_reasons — qualified

The alleged stale negative-profit contradiction is reproduced as two numeric bases, not established stale data: 840212790921 has $80.66 cash floor minus $90 reserve = -$9.34 decision floor; 820472183418 has $71.96 minus $100 = -$28.04. Explanation-only replay changes wording and no dollars. 860226228187 does not currently carry the alleged negative-floor reason. Missing exact iPhone 11 Pro Max pricing makes _model_estimate_source select 13 Pro Max, yielding a $454 ordinary resale midpoint for 840212808494; this is a real weak fallback, not exact-model evidence. For 860228084006, $461 is explicitly the stored 512GB average sale and $424 the average list; scorer correctly reads the sale midpoint, while the guide's own inconsistent high cap/provenance and sample_size=0 remain unverified. Decision confidence is not sold-comparable confidence. 960304079902 correctly leaves profit unavailable for missing Face ID cost.

Review action: Review explicit cash-versus-reserve explanation and a separately gated exact-model valuation policy. Validate resale guide provenance before changing dollar baselines; do not replace the sale value with the list value without evidence. No confirmed profitability is claimed.

### esn_carrier_and_activation_context — confirmed

307330534193 explicitly remains associated with a previous owner's Apple account and cannot activate/access normally, but production misses the account-association phrasing and models normal handset resale. 168923197585 is a stronger fresh case: the full stored seller description says Wi-Fi device only, no calls/text/data on any carrier, and repair will not restore cellular service. Cycle 9910 records no corresponding hard risk, $284 ordinary resale, $43.95 parts and $55.83 expected cash profit, eligible PROFITABLE; the research execution includes a sent event. This proves a classification/valuation mismatch, not an independently verified cause such as blacklist or a specific unlockability state. Carrier lock, bad ESN and account activation remain separate facts. Genuine blacklist control 377725727579 stays blocked.

Review action: Prioritize review of account-access and explicitly unusable cellular-state holds before broader optimization. Require restriction-specific resale evidence or verified restoration rather than applying normal unlocked-handset resale. Do not infer bad ESN merely from carrier lock or check-ESN wording.

### search_attribution_and_coverage — qualified

Zero attributed new items is not proof of a useless query: first-discovery attribution depends on order, capped results and repeated observations. The implementation already rotates public model/repair queries four per cycle, while the previous six-keyword research summary omitted those names. The new retained-result overlap export includes configured and public rotating queries, scoped through the owner's item states. At the first 15:45 ET export it observed 522 owner-associated listing IDs without truncation: back-glass query 33 observed/28 observed only there, battery 36/26, iPhone 13 for repair 31/23 and iPhone 14 for repair 34/27. Those query-only observations are not new-marketplace recall or a causal search-removal experiment. Unequal time windows and 25-result caps cannot establish a market trend.

Review action: Keep the targeted searches and use observed overlap to design a future controlled search-coverage comparison. Prioritize fresh seller terminology and restriction-aware opportunities, preserve negative controls, and avoid treating first-attribution counts as marginal recall.

### obfuscated_mdm_and_dead_wording — qualified

820472409145 spells MDM and LOCK using smart quotes between letters. Literal production matching misses that risk, although other gates already block the listing. The narrow candidate joins separators only within the words mdm and lock, with negation controls. Dead in 960304017707 is newly present in current stored title but absent from an earlier trace; it is ambiguous and is not automatically a diagnosed motherboard failure. Explicit Remote Management Locked 147726430480 and Does Not Power On 168922830050 are already hard blocked. The latter's raw powers_on functionality signal can contradict the hard gate, but it did not create an accepted alert. Explicit no-power 920234312382 remains a control.

Review action: Review targeted MDM deobfuscation and an uncertain-power hold. Preserve battery-dead and dead-display distinctions, negated-management-lock claims and explicit hard-risk controls. Do not treat a changed title as parser nondeterminism.

## Operational evidence and remaining limits

The natural December 12 report refreshed at **08:00:59 ET**, and daily push was provider-accepted **08:01:06 ET**. The owner confirmed receiving the morning notification. The midnight preview was separately confirmed with the app closed and opened Summary. The API does not infer human receipt from provider acceptance.

Conservative post-8e70b8f observation floor: **00:30 ET December 12**. At 15:45 ET: 92 background invocations over 15.17 observed hours; maximum start gap 619.15 seconds; 75 completed, eight failed with actual eBay 429 responses, nine skipped for persisted cooldown. Subsequent cycles recovered. The 24-hour soak has not elapsed and is not passed. Only one successful scheduled AI slot was observed in that window. Completion at 00:05:50 ET was followed by catch-up execution 45685ce13eb2405d9e20c562462caf0a at 15:22:51 ET; successful 05:29/11:29 reviews are absent. Sleep versus connectivity/task failure is unproven. Later catch-up cannot erase the gap.

The old UTC six-hour key could deduplicate a 15:20 ET catch-up against the next 17:29 ET review. Keys now follow the actual Task Scheduler anchor 2026-12-12T04:29:29Z. Original next **17:29:29 ET** trigger preserved. Tests reproduce the collision and verify the fix; the next natural execution remains a production checkpoint.

Existing hosted scanning now monitors separate authenticated Windows contact: expected every 15 minutes, overdue after 45 minutes. The Host Pulse task's first natural run succeeded around **15:46 ET**; production observed recent contact independently from AI success. Hosted housekeeping can enqueue deduplicated system warnings with Windows off. A real later absence/recovery warning has not been observed; fake-clock tests are not outage verification. If the hosted scanner/API/database also stops, this monitor cannot run or deliver; whole-platform outage alerting remains an external limitation. Discord remains unconfigured/unverified. No paid service was added.

Five successful saved research executions supplied 600 distinct semantic records, including 200 distinct archived listing IDs. Latest actual catch-up reviewed 120 records; no extra model execution was launched for this validation. Backlog remains incomplete. Future scheduled reviews receive owner validation metadata, observed configured/public rotating-query overlap and this report, preserving stable identities and current-first archival batches. Do not resolve a finding because a candidate exists. Ambiguous touch/housing repairs, storage abbreviations, accessory nouns, guide provenance and marketplace recall need more evidence.

The iPhone 13 capacity conflict is supported by [Apple's specifications](https://support.apple.com/en-us/111872), listing 128/256/512GB. Model identifiers were checked against [Apple's model reference](https://support.apple.com/en-us/108044) during the audit; that does not verify every seller claim. No current external price was substituted into frozen historical calculations.

Validation: 542 backend tests passed, including accelerated reliability soak; one existing Pydantic deprecation warning. Focused candidate tests passed after the final cover-wording refinement. Working-tree and isolated committed frontend tests/build pass. Pre-task/current Cloudflare previews serve identical index-C7H4l16T.js/index-DKATLGT7.css, matching the committed build; the prior asset checkpoint was outdated. Fresh isolated SQLite upgrade → full downgrade → upgrade passed. Production schema remains 20261211_0013. These checks do not prove uninterrupted scheduled operation.
