# Pricing evidence shadow import

The import path is offline and does not change `repair_values.json`,
`resale_research.json`, runtime scoring, notifications, or database state. It
creates a reviewable JSON snapshot at an explicitly supplied output path.

Run it with a normalized CSV:

```powershell
python -m backend.tools.import_pricing_evidence --input .\pricing-evidence.csv --output .\backend\data\staging\pricing-evidence-shadow.json --as-of 2026-10-16
```

The CSV must include these headers:

```text
record_type,source,source_record_id,model,storage,carrier,condition,repair_disclosure,sale_type,price,currency,observed_at,sold_at,supplier,sku,part_type,stock_status,stock_observed_at,supplier_shipping,warranty,compatibility,technology,refresh_rate_hz,ic_transfer_required,install_concerns,url
```

Use `record_type=sale`, a `source` of `swappa` or `ebay`, and
`sale_type=completed_sale` only for an observed completed transaction. The
record ID, sold date, price, and source URL must be retained from the legitimate
source export. Asking prices and estimates are rejected from sold benchmarks.
Carrier is one of `unlocked`, `att`, `t-mobile`, `verizon`, `other`, or
`unknown`; unknown-carrier evidence stays separate from carrier-matched data.
Condition and repair disclosure are exact evidence labels, so original-condition
and aftermarket-repaired phones do not mix silently. eBay Product Research
exports may be normalized into this schema by the operator; the tool does not
authenticate, scrape restricted pages, infer accepted offer prices, or invent
transaction counts. Swappa price-guide rows may instead use
`record_type=aggregate_benchmark` and `sale_type=aggregate_average_sale`. These
rows are retained in `aggregate_benchmarks` and counted separately; they never
enter individual-sale groups or transaction sample sizes.

For authenticated eBay Product Research data, export the report from the signed-in
eBay account and retain the original export unchanged beside the normalized file.
Map only fields actually present in that export to this schema: the eBay item or
transaction identifier to `source_record_id`, model/storage/carrier to their
respective columns when provided, actual completed amount to `price`, the sale
date to `sold_at`, and the source record/page to `url`. Set
`sale_type=completed_sale` only when the export explicitly identifies a completed
transaction and its realized amount. When an accepted Best Offer amount is hidden
or the export supplies only an asking price, do not estimate the accepted amount;
mark it as `asking_price` (which the importer rejects from sale medians) or omit
it. Leave unavailable attributes blank and record the export's retrieval date in
`observed_at`. This manual normalization is reviewable and makes no assumption
that eBay export columns or sale-value semantics are stable across report types.

Use `record_type=supplier_quote` for a product quote from Injured Gadgets,
Mobile Sentrix, or RepairPartsUSA. Include a product URL, model, part type, SKU
where available, currency, observation date, and stock state. The output records
the requested supplier priority in that order; it retains all quotes instead
of automatically choosing the cheapest. A missing stock state remains unknown.
Capture supplier shipping, warranty, compatibility, display technology and
refresh rate, IC transfer requirement, and installation/calibration concerns
where the source documents them. Missing shipping stays null and explicitly
incomplete; the importer does not claim supplier shipping, warranty,
compatibility, calibration, or install concerns unless provided in the source.

The output records completed-sale medians and sample sizes separately for the
30-, 60-, and 90-day windows, retains aggregate average-sale rows separately,
and keeps individual source records for review.
These are observed price summaries, not predicted resale values or cash-profit
estimates. Existing resale benchmarks still have no carrier- or repair-disclosure
matched snapshot, so this shadow output does not feed production scoring.
