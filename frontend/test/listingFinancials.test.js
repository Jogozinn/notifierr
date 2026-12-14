import assert from "node:assert/strict";
import { test } from "node:test";
import { listingFinancials, expectedProfitText, conservativeProfitText, money, scoringExplanation } from "../src/listingFinancials.js";

test("unknown expected profit never acquires speculative upside or fictional zero", () => {
  assert.equal(listingFinancials({profit_high: 250}).expected, null);
  assert.equal(expectedProfitText({profit_high: 250}), "Unknown");
  assert.equal(listingFinancials({estimated_profit_available: false, profit_mid: 80}).expected, null);
  assert.equal(listingFinancials({estimated_profit_available: true, estimated_profit: 80, cash_profit_available: false}).expected, null);
  assert.equal(conservativeProfitText({}), "Unknown");
  assert.equal(money(null), "Unknown");
});

test("zero floors and negative conservative profit retain their meaning", () => {
  const f = listingFinancials({profit_mid: 99, estimated_profit: 0, profit_low: -14, profit_high: 120});
  assert.equal(f.expected, 0);
  assert.equal(f.conservative, -14);
  assert.equal(f.upside, 120);
  assert.equal(expectedProfitText({profit_mid: 99, estimated_profit: 0}), "$0");
});

test("cash estimates, incomplete repairs, reserve and actual eligibility stay independent", () => {
  const f = listingFinancials({profit_mid: 79, profit_low: -14, risk_buffer: 65,
    estimated_parts_cost: 47, estimated_parts_cost_available: false,
    alert_decision: {eligible: false}, parts_pricing_status: "estimated"});
  assert.equal(f.expected, 79);
  assert.equal(f.repair, null);
  assert.equal(f.reserve, 65);
  assert.equal(f.eligible, false);
  assert.equal(f.repairUncertain, true);
  assert.equal(listingFinancials({estimated_profit: 40, profit_mid: 90}).expected, 40);
  assert.equal(listingFinancials({planning_risk_reserve: 20, risk_buffer: 80}).reserve, 20);
});

test("landed cost requires both components and exact zero is supported", () => {
  assert.equal(listingFinancials({price: 100}).landed, null);
  assert.equal(listingFinancials({price: 100, shipping: 7}).landed, 107);
  assert.equal(listingFinancials({total_cost: 0}).landed, 0);
});

test("legacy scoring notes name the reserve basis without changing figures or eligibility", () => {
  assert.match(scoringExplanation("Expected profit below threshold; Conservative profit is negative"), /after risk reserve/);
  const original={profit_mid:79,profit_low:-14,risk_buffer:65,alert_decision:{eligible:true}};
  const before=structuredClone(original);
  scoringExplanation("Only upside case works");
  assert.deepEqual(original,before);
});
