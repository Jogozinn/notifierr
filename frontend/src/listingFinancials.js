export function numberOrNull(value) {
  if (value === null || value === undefined || value === "") return null;
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
}

export function money(value) {
  const n = numberOrNull(value);
  return n === null ? "Unknown" : new Intl.NumberFormat("en-US", {
    style: "currency", currency: "USD", maximumFractionDigits: 0,
  }).format(n);
}

export function listingFinancials(item = {}) {
  const available = item.estimated_profit_available !== false &&
    item.cash_profit_available !== false && item.cash_profit_analysis?.available !== false;
  const expected = available ? numberOrNull(item.estimated_profit ?? item.profit_mid) : null;
  const conservative = available ? numberOrNull(item.profit_low) : null;
  const upside = available ? numberOrNull(item.profit_high) : null;
  const repair = item.estimated_parts_cost_available === false ? null : numberOrNull(item.estimated_parts_cost);
  const price = numberOrNull(item.price), shipping = numberOrNull(item.shipping);
  return {
    expected, conservative, upside, repair,
    landed: numberOrNull(item.total_cost) ?? (price !== null && shipping !== null ? price + shipping : null),
    resale: numberOrNull(item.resale_mid ?? item.resale_value),
    reserve: numberOrNull(item.planning_risk_reserve ?? item.cash_profit_analysis?.risk_reserve ?? item.risk_buffer),
    eligible: item.alert_decision?.eligible ?? item.tier_eligible ?? null,
    repairUncertain: !["verified_screenshot", "verified_screenshot_and_page", "user_override", "verified"].includes(item.parts_pricing_status),
  };
}

export const expectedProfitText = item => money(listingFinancials(item).expected);
export const conservativeProfitText = item => money(listingFinancials(item).conservative);
export const landedCostText = item => money(listingFinancials(item).landed);
export const repairCostText = item => money(listingFinancials(item).repair);
export const resaleText = item => money(listingFinancials(item).resale);

export function scoringExplanation(value = "") {
  // Scorer explanations use cash minus reserve; alert criteria are a separate decision.
  return String(value)
    .replaceAll("Conservative profit is negative", "Conservative profit after risk reserve is negative")
    .replaceAll("Expected profit below threshold", "Profit after risk reserve below the preferred scoring threshold")
    .replaceAll("Only upside case works", "Only upside after risk reserve meets the scoring threshold");
}
