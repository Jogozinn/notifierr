# Patch 3B shadow evidence report

Evidence was captured on Oct. 16, 2026 local time (Oct. 17 UTC). All outputs
are audit artifacts. No production resale/repair prices, thresholds, database
records, scheduled jobs, alerts, or purchases were changed.

## Evidence coverage

The shadow import accepted 10 identifiable Swappa completed-sale records, 47
storage-level aggregate average-sale rows (23 from Notifierr's Oct. 4 research
file and 24 from Swappa's Oct. 16 public guides), and 33 public supplier-price
observations (Injured Gadgets 8, MobileSentrix 16, RepairPartsUSA 9). It rejected
zero rows. Aggregate rows are stored separately and never increase the
individual sale count. Individual sales cover 7 model/storage/carrier segments:
15 Pro Max 256GB unlocked (2); 16 Pro 256GB unlocked (3); 16 Pro Max 256GB
unlocked (1) and AT&T (1); 16 128GB unlocked (1); 17 Pro 512GB unlocked (1);
and 15 Pro 128GB T-Mobile (1). This is far below the requested 10–20 sales for
each priority segment. No observed sales cover 17 Pro Max or 17 Pro 256GB.

The 47 aggregates cover 7 target models and their listed storage tiers, but
Swappa does not publish transaction counts alongside these average-sale rows
or a carrier/repair-disclosure split in the captured guide. They are directional
baselines only. For example, Swappa's Oct. 16 guide reports $575 average sale
for iPhone 15 Pro Max 256GB, $691 for 16 Pro 256GB, $747 for 16 Pro Max 256GB,
$917 for 17 Pro 256GB, and $1,015 for 17 Pro Max 256GB. The guide's current
carrier table is a listing-price/availability view, not carrier-specific sold
transactions. See [15 Pro Max](https://swappa.com/prices/apple-iphone-15-pro-max),
[16 Pro](https://swappa.com/prices/apple-iphone-16-pro),
[16 Pro Max](https://swappa.com/prices/apple-iphone-16-pro-max),
[17 Pro](https://swappa.com/prices/apple-iphone-17-pro), and
[17 Pro Max](https://swappa.com/prices/apple-iphone-17-pro-max).

The repository's Oct. 4 research used `sample_size=0`; its aggregate average-sale
values were $582 for 15 Pro Max 256GB, $701 for 16 Pro 256GB, $750 for 16 Pro
Max 256GB, $911 for 17 Pro 256GB, and $1,017 for 17 Pro Max 256GB. Against the
Oct. 16 guide rows, those values moved to $575 (-$7), $691 (-$10), $747 (-$3),
$917 (+$6), and $1,015 (-$2), respectively. These are changes between two
aggregate guide snapshots, not sample-based market movements. The Oct. 4 rows
are stale against the importer's seven-day benchmark target; the Oct. 16 rows are
within target.

The supplier observations include OLED panels, batteries, adhesive, back glass,
and housing components. Eleven of 33 rows expose an SKU; no page supplied an
account-independent landed shipping amount. Public page/cart/stock indications
were captured, but none were checkout-verified. The importer marks all 33 price
and stock observations within its freshness target because their evidence
capture timestamps are current; this describes capture age, not a supplier
guarantee that a cached/catalog price or inventory count remains available at
checkout. No quote is a purchase invoice. Suppliers were retained individually
in configured priority order. LCD Incell offers are kept distinct from OLED.

Notable verifiable examples include MobileSentrix iPhone 17 Pro Max XO7 120Hz
OLED, SKU `107182114142`, $65.05 (page indicated ships today), and US battery,
SKU `107182228418`, $24.63; Injured Gadgets iPhone 16 Pro Max Grade A OEM-pull
back glass, SKU `IP16PM-BackHousing-DesertTitanium-GradeA`, $135 (six listed in
stock); and RepairPartsUSA iPhone 16 Pro Max back-glass/frame assembly, SKU
`i16ProMax-Back-Desert`, $23.99. The latter is an aftermarket assembly and must
not be equated with genuine OEM. MobileSentrix's genuine full back housing with
preinstalled battery, SKU `107282214461`, was $511.91 and explicitly out of
stock. A cheaper Grade C mid-frame at $50.64 is only a subassembly, not a full
housing replacement. Supplier shipping, calibration steps, water-resistance
restoration, and fit outcomes remain unverified.

Confidence is high for an individual Swappa sale amount/status when the source
page explicitly shows SOLD and a closed date, but low for segment-level
representativeness. Confidence is low-to-moderate for storage average-sale
benchmarks because Swappa omits transaction counts and carrier/repair matching
for those rows. Supplier quote provenance is moderate; checkout price and stock
confidence is low. Historical listing-profit confidence is low because archived
prices are not verified purchases, some repair costs are missing, and several
cash expenses are not configured.

Individual Swappa examples include [15 Pro Max 256GB unlocked, $650, sold Sep.
20](https://swappa.com/listing/view/LAKB25986) and [$645, sold Aug.
24](https://swappa.com/listing/view/LAIY97464), each with battery/condition
disclosures; [16 Pro 256GB unlocked, $711, sold Aug. 21, with a disclosed
120Hz replacement screen](https://swappa.com/listing/view/LAIS41337); and [15
Pro 128GB T-Mobile locked, $399, sold Oct. 11, 79% battery, clean IMEI and no
iCloud lock stated](https://swappa.com/listing/view/LAKU61285). This supports
carrier-locked resale as a real segment without assuming an unlock. The sale
pages expose the individual transaction records; the dates and attributes are
retained in the evidence CSV.

## Historical listing replay

The repository's Oct. 4–14 research bundles contain 883 unique listing records
for the requested models, dated Aug. 10, 2024 through Oct. 14, 2026. The compact
Codex review subset contains 111 of those target-model rows. Twenty whole-phone
eBay listing records were evaluated from that subset.
Their `purchase_total` values are retained as archived listing-price estimates;
the archive does not prove purchase, accepted Best Offer, or shipping. Fifteen
had model-specific captured part prices for every title/flag repair and a
model/storage Swappa scenario; five had at least one missing required part quote
and therefore no cash-profit or buying ceiling. Original listing descriptions
and photos were not retained in the archive, so all evaluations require review
of the live/historical source listing before action.

The calculations call the existing `backend.profitability.calculate_cash_profit`
function. The typical scenario uses Swappa's storage average-sale figure; the
conservative sensitivity is an explicit 10% haircut, not an observed sold price.
Repair disclosures and device condition are not matched to these guide averages.
The existing payout formula is sale price minus Swappa's 3% seller fee and
PayPal's 3.49% + $0.49 processing fee applied to sale price plus the 3% buyer
fee (plus buyer tax when configured). Cash profit then subtracts item price,
purchase tax, inbound shipping, parts, parts tax, supplier shipping, consumables,
packaging, other costs, and outbound shipping. The $100/$150 maximum item-price
ceilings solve that same formula for the selected target profit. The model uses
the repository's outbound shipping tiers. Unknown inbound shipping, supplier
shipping, purchase
and parts tax, packaging, consumables, and other costs are set to $0 for the
displayed calculation and called out in each JSON record. Repair labor is not
deducted; repair time and a risk reserve are not configured in these records.
Therefore these are optimistic, provisional cash-profit scenarios, not realized
profits or safe-to-buy recommendations. No carrier-unlock premium is added.

| Archived listing | Archive price field | Parts priced | Conservative / typical cash profit before missing costs | Archive estimate / decision |
|---|---:|---:|---:|---|
| [15 Pro Max 256GB, cracked screen + back glass](https://www.ebay.com/itm/327388149101) | $250.00 | $177.21 | $35.67 / $89.38 | $168 / watch; ended/unavailable |
| [16 Pro Max 256GB, cracked back](https://www.ebay.com/itm/189042341125) | $495.00 | $135.00 | -$28.53 / $41.25 | $220 / profitable; recorded eBay price is not verified as accepted Best Offer or purchase |
| [16 Pro Max 256GB, AT&T-only bad LCD + cracked back](https://www.ebay.com/itm/189023082715) | $358.97 | $196.15 | $46.35 / $116.13 | $48.78 / watch |
| [17 Pro 256GB AT&T-only cracked screen](https://www.ebay.com/itm/227484658955) | $539.95 | $51.14 | $153.29 / $238.95 | $71.48 / watch |
| [15 Pro Max 256GB AT&T battery defect](https://www.ebay.com/itm/137765193801) | $350.00 | $33.97 | $78.91 / $132.62 | $51.13 / watch |

The 15 Pro Max screen-plus-back-glass case charges two distinct physical repairs
once each. Its $100 typical-scenario purchase ceiling is $239.38, below the
archived $250 listing figure; the conservative ceiling is $185.67. The 16 Pro
Max AT&T listing with two repairs has a typical $100 ceiling of $375.10, only
$16.13 over the archived listing figure before missing costs. The 17 Pro screen
case clears $150 in the 10%-haircut scenario, but still needs carrier-specific
resale, ownership/Activation Lock/IMEI, complete-condition, shipping, and checkout
verification.

The replay materially changes conclusions: a 16 Pro Max listing previously
shown as profitable at $220 expected profit becomes $41.25 typical and -$28.53
conservative before unconfigured costs. Conversely, some screen-only listings
become stronger candidates when a model-specific OLED quote is used. These are
comparisons with archived Notifierr decisions, not a live production rescore.

## eBay, visibility, and remaining gaps

Individual public Swappa sold pages were accessible. No authenticated eBay
Product Research export was available in the repository or this session. Public
eBay pages sometimes show a listing price with “or Best Offer”; that does not
reliably expose the accepted amount. The historical eBay archive is useful for
listing IDs, titles, dates, and Notifierr's recorded price/decision, but it is
not proof of an acquisition. The importer documentation now describes how to
preserve the raw authenticated export and manually normalize only fields it
actually exposes; hidden offer amounts must remain unknown.

Across the 883-row target-model research bundle, 22 decisions were eligible for
a profitable/review/gem tier. The buckets were 480 needs-data, 296 watch, 47
avoid, 38 good, 13 review, 8 profitable, and 1 gem. The largest overlapping
blockers were score minimum (795), review-profit minimum (788), missing resale
evidence (550), too old (371), and stale (302). There were no PURCHASED, SOLD,
or FAILED_REPAIR outcomes in these research records. Existing hard-risk gates
blocked 7 Activation-Locked, 2 iCloud-Locked, 6 financed, 8 liquid-damage, 9
no-power, and 1 blacklisted record, among others. These remain out of routine
recommendations. The frontend's Needs Data view and All view provide a manual
review path for many non-alert items, while alert eligibility still excludes
them; stale/unavailable items are not actionable current opportunities.

The archive recorded 18 cases with the manual-review reason “Parts-only listing
lacks power/iCloud/IMEI proof,” 162 with “Read description listing,” 14 with
“Missing part price,” and 640 with “Parts estimate not verified.” These are
review reasons, not proof the seller omitted a statement. Full source
descriptions were not saved, so the audit cannot confirm whether any seller
actually stated “Find My off” or “iCloud signed out.” Carrier evidence appears
in the archive's classification flags for 561 of 883 rows; the rest should not
receive an unlock assumption.

The archive contains titles and derived flags, not full descriptions or images.
Thus missing explicit iCloud-off language and title-only descriptions cannot be
reliably audited at source-row level. Some rows have no archived
`carrier_or_unlocked` classification evidence; the evaluation preserves unknown
carrier status and adds no unlock premium. The existing frontend has a Needs
Data view and item manual
review fields, while alert eligibility applies separate stale, score, and hard
risk gates. The smallest next data improvement is to retain fetched description
text/provenance and surface high-upside needs-data cases in the review queue;
this audit does not change those behaviors. Missing model-specific back-glass,
full-housing, supplier shipping, carrier-matched sale evidence, and
aftermarket-repair sold evidence should remain explicit unknowns.

## Artifacts

- `patch-3b-evidence.csv`: normalized, source-linked individual sales, aggregate
  guides, and supplier page quotes.
- `patch-3b-shadow.json`: output from the existing shadow importer; no baseline
  replacement.
- `patch-3b-coverage.json`: machine-readable coverage and freshness counters.
- `historical-listing-evaluations.json`: 20 archived listing calculations,
  current/archive decision comparison, uncertainties, and source URLs.

The import command was:

```powershell
python -m backend.tools.import_pricing_evidence --input .\audit\pricing-evidence\patch-3b-evidence.csv --output .\audit\pricing-evidence\patch-3b-shadow.json --as-of 2026-10-16
```

The command completed with `sales=10, aggregate_benchmarks=47,
supplier_quotes=33, rejected=0`. `python -m pytest
tests/test_pricing_intelligence.py tests/test_profitability.py -q` passed all 14
tests. In the broader focused run including `tests/test_injuredgadgets_updater.py`,
26 tests passed and 2 errored during `tmp_path` fixture setup because Windows
denied access to pytest's shared temporary `.lock` files; those two tests did
not reach their assertions. No assertion failure was observed.
