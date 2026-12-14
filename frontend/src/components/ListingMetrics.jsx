import { listingFinancials, money } from "../listingFinancials.js";

export default function ListingMetrics({ item, readOnly = false }) {
  const f = listingFinancials(item);
  return <section className="listing-financials" aria-label="Modeled profit and costs">
    <dl className="listing-profit-grid">
      <div className={f.expected === null ? "" : f.expected < 0 ? "financial-negative" : "financial-positive"}>
        <dt>Modeled expected profit</dt><dd>{money(f.expected)}</dd>
      </div>
      <div className={f.conservative !== null && f.conservative < 0 ? "financial-negative" : ""}>
        <dt>Conservative profit</dt><dd>{money(f.conservative)}</dd>
      </div>
    </dl>
    <dl className="listing-cost-grid">
      <div><dt>Landed cost</dt><dd>{money(f.landed)}</dd></div>
      <div><dt>Repair estimate</dt><dd>{money(f.repair)}</dd></div>
      <div><dt>Resale estimate</dt><dd>{money(f.resale)}</dd></div>
    </dl>
    <p className="listing-estimate-note">{f.repair === null ? "Repair cost incomplete." : f.repairUncertain ? "Repair cost or scope needs verification." : "Parts priced; confirm the full repair scope."}
      {!readOnly && item.manual_review_needed ? " Review required." : ""}
      {!readOnly && f.eligible !== null ? (f.eligible ? " Alert criteria met." : " Alert criteria not met.") : ""}
    </p>
    <details className="listing-assumptions">
      <summary>Assumptions and modeled upside</summary>
      <p>Cash estimates before the risk reserve. Verify condition, repair scope, fees and resale. No profit is confirmed.</p>
      <dl className="listing-cost-grid"><div><dt>Modeled upside</dt><dd>{money(f.upside)}</dd></div><div><dt>Risk reserve</dt><dd>{money(f.reserve)}</dd></div></dl>
      <p>{readOnly ? "Eligibility recorded at report time: " : "Current alert criteria: "}{f.eligible === true ? "met" : f.eligible === false ? "not met" : "unknown"}.</p>
      {item.alert_decision?.blocking_reasons?.length ? <p>{item.alert_decision.blocking_reasons.map(s => s.replaceAll("_", " ").toLowerCase()).join(" · ")}</p> : null}
      <p>Preferred scoring thresholds and alert criteria are separate from these cash estimates.</p>
    </details>
  </section>;
}
