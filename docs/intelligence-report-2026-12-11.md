# First production intelligence report — December 11, 2026

Production report `eaf7d1e939784af8ac1a55e67fb5882d`; generated at 11:28 PM Eastern. Actual authenticated Codex run `1a8718fa38494626a39bdc1583ef9ed1`, model `gpt-6.1-terra`. The owner confirmed the report notification appeared on the iPhone while the app was closed.

[Open the stored report](https://notifierr.notifierr.workers.dev/?report=eaf7d1e939784af8ac1a55e67fb5882d)

## Conclusion

Prioritize push-subscription delivery and extraction of repair scope before relying on alert rankings. Qualifying listings have documented skipped push events, while other apparent opportunities are correctly blocked by missing data, hard risks, or unavailability. The strongest current classification lead is a seller-template pattern that assigns motherboard risk and screen repair to descriptions that do not substantiate either conclusion. Its attractive estimates remain highly uncertain because the seller warns of significant, untested defects. Cracked-glass wording and additional charging-port, battery, and camera defects also need review. Counterevidence matters: the explicit motherboard, replacement-screen, lot, no-power, and blacklisted examples support retaining those protections.

## Investigation of the 484 newly collected listings

The fixed audit window is December 10, 9:56 PM through December 11, 9:56 PM Eastern (the exact UTC endpoint is `2026-12-12T02:56:43.640987+00:00`). Python joined the eligible trace IDs to first-seen timestamps and notification dispositions: **45 eligible scoring events, 44 distinct newly collected listings, all 44 with `push_device_not_subscribed` skips; nine also had later unavailable-listing cancellations**. There were 861 skip events and ten unavailable cancellations overall; event counts are not unique listing counts. Final availability and user policies can still prevent delivery. The consolidated report uses a separately rolling 24-hour operations window and therefore has different activity totals.

The deterministic audit reports 45 eligible scoring rows for 44 distinct listings; this is scoring eligibility, not a delivery count. Active 820469319026, 860225782127, and 287794064146 have eligible decisions and documented unsubscribed-device skips. Sold 206764253096 and 407427826005 had earlier eligible traces and skipped pushes, followed by unavailable cancellations; they are no longer present opportunities. By contrast, 407427837599 is ineligible because expected profit is below the review minimum, and 377725727579 is blocked by blacklisting and other recorded gates. A profitable, good, review, or alerted classification alone does not prove notification eligibility or delivery. The historical reports identified an apparent gap but lacked event-level causes; the present skip records add direct evidence for the subscription failure category.

## Current modeled opportunities

- [Apple iPhone 14 Pro Max 256GB Black iOS Cracked Screen/Back 75-79% (A2651)](https://www.ebay.com/itm/860226228187?_skw=iPhone+broken&hash=itemc8497a8fdb:g:UssAAeSwksxrHMFg): expected estimate $180.38; floor $136.48. Expected profit below threshold; Only upside case works; Low-confidence pricing needs stronger profit; Profit depends on mint resale; Parts estimate not verified; Low-confidence pricing; Description supports whole-phone review; Pricing confidence prevents Best Pick; Reviewable despite parts/pricing gap; Best Offer available
- [Apple iPhone 15 Pro Max 256GB Black (Cracked Back)](https://www.ebay.com/itm/287794064146?_skw=iPhone+broken&hash=item4301dceb12:g:Qg8AAeSwN~FrHIdf): expected estimate $91.13; floor $36.95. Expected profit below threshold; Parts estimate not verified; Description supports whole-phone review; Pricing confidence prevents Best Pick; Reviewable despite parts/pricing gap; Best Offer available
- [Apple iPhone 16 Pro Max 256GB Desert Titanium - Cracked Screen-Unlocked](https://www.ebay.com/itm/820469319026?_skw=iPhone+broken&hash=itembf07c84572:g:5HAAAeSwb1trHK9C): expected estimate $71.75; floor $1.7. Expected profit below threshold; Best Offer available
- [Broken Unlocked Apple iPhone 12 Pro Max 128GB Cracked Screen](https://www.ebay.com/itm/860225782127?_skw=iPhone+broken&hash=itemc84973c16f:g:AhgAAeSwjcVrHIzC): expected estimate $70.52; floor $36.89. Expected profit below threshold; Parts estimate not verified; Description supports whole-phone review; Pricing confidence prevents Best Pick; Reviewable despite parts/pricing gap; Best Offer available

Estimates require listing/repair verification and are not realized profits. The additional-defect finding below challenges one of these apparent opportunities.

## Findings and regression proposals

### Box-only and mixed-phone lots escape explicit component or lot classification

Identity `component_and_lot_boundary` · developing · confidence high.

The two box-only listings remain ambiguous even though their traces contain box_only component signals. 960301267172 says iPhone 13 and 11, lot 2, and 128246667341 names an iPhone 12 and X, but neither receives the lot hard flag. Historical 206757084367 appears to describe an OEM screen yet was treated as a whole phone and eligible for review; its $571.53 expected profit is a model artifact, not a present opportunity. Conversely, current 900164209400 is correctly rejected as a replacement screen.

Recommendation: Propagate explicit box-only and multi-device signals to the item classification, with safeguards for a handset sold with its box. Review ambiguous OEM-screen titles as components unless handset evidence resolves them.

Proposed regression: Test empty box, phone with box, lot 2, two named phones, replacement screen, and cracked-screen handset examples; prohibit single-phone resale valuation for confirmed lots and components.

Listings: [v1|267870319352|0](https://www.ebay.com/itm/267870319352), [v1|267870311730|0](https://www.ebay.com/itm/267870311730), [v1|960301267172|0](https://www.ebay.com/itm/960301267172), [v1|128246667341|0](https://www.ebay.com/itm/128246667341), [v1|206757084367|0](https://www.ebay.com/itm/206757084367), [v1|900164209400|0](https://www.ebay.com/itm/900164209400)

### Front and rear glass wording leaves known damage unpriced

Identity `cracked_glass_terminology_missed` · new · confidence high.

168921562316 describes severely shattered front and rear glass and intermittent focus trouble, yet has no detected repair issue and a zero parts estimate. 940162633828 says cracked front glass in both title and description but also has no detected repair issue. 880199435503 says cracked glass without identifying the surface, while 168921696977 reports a shattered back and battery issue but only the battery is recognized. Missing or ambiguous scope prevents a defensible profit estimate.

Recommendation: Recognize front, rear, and shattered-glass variants while retaining surface ambiguity where unspecified; separately capture focus trouble and require manual scope verification.

Proposed regression: Replay these phrases with front-only, rear-only, unspecified-glass, and intact-glass controls; verify repair signals, uncertainty, and no double counting.

Listings: [v1|168921562316|0](https://www.ebay.com/itm/168921562316), [v1|940162633828|0](https://www.ebay.com/itm/940162633828), [v1|880199435503|0](https://www.ebay.com/itm/880199435503), [v1|168921696977|0](https://www.ebay.com/itm/168921696977)

### Scoring eligibility does not reach a subscribed push device

Identity `eligible_notification_delivery_gap` · developing · confidence high.

The trace audit reports 45 eligible scoring rows representing 44 distinct listings. Active 820469319026, 860225782127, and 287794064146 have eligible decisions and documented push_device_not_subscribed skips. The latter two have status alerted, which is not proof of delivery. 206764253096 and 407427826005 were eligible in earlier traces, had skipped pushes, and were subsequently cancelled as unavailable; both are now sold in the snapshot. Operations report 861 skipped events and 10 unavailable cancellations, with zero attempts and zero sends. Event counts are not unique listings.

Recommendation: Reconcile scoring, user delivery policy, device subscription, final availability, and delivery outcomes by listing and timestamp. Make subscription health visible and avoid repeated futile push attempts.

Proposed regression: Simulate eligible listings with subscribed and unsubscribed devices, repeated rescoring, and a later unavailable state; assert distinct eligibility, skip, cancellation, and delivered states without duplicate sends.

Listings: [v1|820469319026|0](https://www.ebay.com/itm/820469319026), [v1|860225782127|0](https://www.ebay.com/itm/860225782127), [v1|287794064146|0](https://www.ebay.com/itm/287794064146), [v1|206764253096|0](https://www.ebay.com/itm/206764253096), [v1|407427826005|0](https://www.ebay.com/itm/407427826005)

### Model coverage and storage mismatches can suppress or distort valuation

Identity `model_storage_coverage_and_mismatch` · developing · confidence high.

The 16e titles 336939073140 and 880199089953 are model unknown; 147725240970 identifies SE third generation but is reduced to iPhone SE with missing resale. Historical 880191053692 is flagged iPhone 13/64GB model-spec mismatch yet remains review eligible with a $280 resale estimate. Trace-only 840212808494 uses a $454 midpoint for an iPhone 11 Pro Max 64GB, matching the supplied iPhone 13 Pro Max repair-baseline midpoint; the trace does not explain the mapping. These records require validation, not automatic substitution.

Recommendation: Preserve model generation and unresolved specification conflicts; audit nearest-model resale provenance and require evidence before accepting a model-specific price.

Proposed regression: Replay 16e, SE third generation, an explicit incompatible model/storage pair, and an uncovered older model; require distinct model identity, mismatch review, and transparent fallback provenance.

Listings: [v1|336939073140|0](https://www.ebay.com/itm/336939073140), [v1|880199089953|0](https://www.ebay.com/itm/880199089953), [v1|147725240970|0](https://www.ebay.com/itm/147725240970), [v1|880191053692|0](https://www.ebay.com/itm/880191053692), [v1|840212808494|0](https://www.ebay.com/itm/840212808494)

### Negation produces misleading unlock and power signals

Identity `negation_and_functionality_signals` · new · confidence high.

227658149191 says Not Unlocked but is marked unlocked. 168921625241 says it cannot turn on most of the time and reports restore error 9, yet has powers_on and an activation-lock warning despite the seller saying no iCloud lock. 287794126322 says working condition is unknown and functions untested, while its trace says fully_functional and its record says powers_on. 377725727579 reports iCloud lock off but receives activation_lock_reported; its obfuscated blacklist disclosure is nevertheless correctly blocked.

Recommendation: Use negation- and context-aware extraction with separate seller-reported, contradictory, and unverified states. Retain the explicit blacklist block and the serious intermittent-power uncertainty.

Proposed regression: Test Not Unlocked, no iCloud lock, cannot turn on most of the time, and may not be fully functional against affirmative and genuinely locked or nonworking controls.

Listings: [v1|227658149191|0](https://www.ebay.com/itm/227658149191), [v1|168921625241|0](https://www.ebay.com/itm/168921625241), [v1|287794126322|0](https://www.ebay.com/itm/287794126322), [v1|377725727579|0](https://www.ebay.com/itm/377725727579)

### Pricing confidence and review explanations overstate certainty

Identity `pricing_confidence_and_stale_reasons` · developing · confidence high.

820469319026 has high decision confidence despite seller feedback of one, an unverified iCloud state, and a $1.70 modeled floor; its storage-specific resale baseline is labeled medium with sample_size zero. 880199435503 has no identified repair but parts cost available at zero. 860226228187 has low-confidence approximate parts pricing and a $136.48 floor, while its manual reason says only the upside case works. Sold 206764253096 similarly says conservative profit is negative although its supplied floor is $86.43. These contradictions may reflect stale or differently scoped calculations; provenance is not supplied.

Recommendation: Separate data availability, repair-scope confidence, resale evidence, and overall decision confidence. Regenerate or timestamp review explanations against the same valuation snapshot; represent unknown costs as unknown.

Proposed regression: Reprice a listing after its floor changes and assert explanations match the displayed snapshot; verify unknown repair scope is not presented as a verified zero-cost repair and zero-sample resale does not imply validated high confidence.

Listings: [v1|820469319026|0](https://www.ebay.com/itm/820469319026), [v1|880199435503|0](https://www.ebay.com/itm/880199435503), [v1|860226228187|0](https://www.ebay.com/itm/860226228187), [v1|206764253096|0](https://www.ebay.com/itm/206764253096)

### Salvage descriptions appear to trigger unsupported board and screen findings

Identity `salvage_template_false_motherboard_and_screen` · developing · confidence high.

The supplied descriptions say complete devices intended for salvage, with significant possible hardware, firmware, or software repairs and limited testing; they do not mention a motherboard. Nevertheless these records receive HARD_RISK_MOTHERBOARD. For 336939079553 and 336939100694, the seller says SCREEN GLASS: GOOD, yet screen_display_issue and a screen cost are assigned. 336939057247 instead explicitly says screen glass cracked. The two 16 Pro listings have modeled expected profits of $239.83 and $264.83, respectively, but unknown defects and lock status make those figures speculative. A cycle trace shows 336939100694 changing from missing-data to a motherboard rejection after detail enrichment.

Recommendation: Replay the seller template with source-span attribution and distinguish generic salvage language, good glass, cracked glass, and explicit board faults. Route uncertain complete devices to manual review without assuming they are repairable.

Proposed regression: Replay the supplied good-glass and cracked-glass templates alongside an explicit motherboard-fault handset and a motherboard-only listing; require supported spans for each defect and preserve genuine hard-risk and component blocks.

Listings: [v1|336939079553|0](https://www.ebay.com/itm/336939079553), [v1|336939057247|0](https://www.ebay.com/itm/336939057247), [v1|336939100694|0](https://www.ebay.com/itm/336939100694), [v1|336939103862|0](https://www.ebay.com/itm/336939103862), [v1|336939068200|0](https://www.ebay.com/itm/336939068200)

### Additional defects undermine otherwise eligible repair estimates

Identity `unpriced_additional_defects` · developing · confidence high.

Active 287794064146 is eligible with $32 estimated parts and $91.13 expected profit, but its description says the charging port does not work; the trace detects only cracked back. Active 407427837599 reports a significantly degraded 79% battery while its $27 parts estimate covers back glass; it is already ineligible at $17.52 expected profit. Trace-only 900163518110 mentions cracked back and camera but detects only back glass; 840212827600 mentions bad audio but prices only battery. These are estimated margins, not realized returns.

Recommendation: Capture explicitly reported additional defects and either include a supported repair scenario or mark the estimate incomplete; verify the parts and diagnosis before purchase.

Proposed regression: Replay broken charging-port, degraded-battery, cracked-camera, and bad-audio examples with working-component controls; ensure an unresolved defect cannot silently receive a complete single-repair estimate.

Listings: [v1|287794064146|0](https://www.ebay.com/itm/287794064146), [v1|407427837599|0](https://www.ebay.com/itm/407427837599), [v1|880199435503|0](https://www.ebay.com/itm/880199435503), [v1|900163518110|0](https://www.ebay.com/itm/900163518110), [v1|840212827600|0](https://www.ebay.com/itm/840212827600)

## Search effectiveness

All six configured keywords ran 144 times and returned 3,600 results each in the supplied summary. Broken attributed 396 new items and 45 eligible results; cracked screen attributed 34 new items and 13 eligible results. Back glass cracked and bad battery each attributed zero new items but still show eligible results, so attribution and eligibility counts must not be treated as independent or additive. Parts only attributed four new items and no eligible results, while read description attributed 14 new items and one eligible result. These figures support investigating overlap, term-specific recall, and enrichment yield, but do not prove redundant searches or missed marketplace coverage. Selected records, missing descriptions, deferred records, rescoring, and the bounded time window limit conclusions.

## Limits and unfinished evidence

- The parent selected 120 records: 80 current and 40 archive. Coverage reports 2,769 deferred records; this priority sample is not representative and does not support population precision, recall, or false-negative rates.
- The Python summary reports 95 selected records with missing descriptions. Long strings were excerpted, and only 106 of 532 trace rows were supplied; unsupported extracted signals could originate in omitted fields or different snapshots.
- The operational window ends 2026-12-12 02:56:43 UTC; some current records postdate it. The latest 500 cycle records bound the operations summary, so full coverage beyond that bound cannot be assumed.
- No verified acquisition, repair, resale, net-profit, or human-feedback outcomes are supplied. Asking prices, modeled profits, and sold or ended statuses do not establish user transactions or realized results.
- The hypothesis that every eligible scoring result was deliverable is rejected: final availability, user delivery policy, and subscription state are separate. Delivery evidence does not establish a final delivery outcome for every eligible listing.
- The hypothesis that every rejected salvage handset is a profitable missed purchase is unsupported: seller-described unknown defects, activation status, and untested condition remain material.
- Historical archive records are not presented as current opportunities. Their availability at the original scoring time cannot always be reconstructed.

This is a bounded review of 120 records, not a completed review of the backlog. Production correctly labels the report incomplete because 2,769 records were deferred. Scoring rules and pricing baselines were not changed.
