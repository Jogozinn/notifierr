import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { intelligenceRoute, intelligenceLink, reportBriefing, reportOpportunities, discoveryBrief } from "../src/intelligencePresentation.js";

const legacy = JSON.parse(readFileSync(new URL("./fixtures/legacyIntelligenceReport.json", import.meta.url), "utf8"));
const current = JSON.parse(readFileSync(new URL("./fixtures/currentIntelligenceReport.json", import.meta.url), "utf8"));

test("the real newly generated report uses native briefing fields and change-only discoveries", () => {
  const brief = reportBriefing(current.content);
  assert.ok(!brief.legacy_excerpt);
  assert.match(brief.summary, /owner|faults/);
  assert.ok(current.content.daily_discoveries.length <= 3);
  assert.ok(current.content.findings.length > current.content.daily_discoveries.length);
  assert.ok(current.content.conclusion.length > brief.summary.length);
  assert.ok(reportOpportunities(current.content).every(item => item.alert_decision.eligible === true));
});

test("the real December 11 report gets a bounded briefing without losing technical evidence", () => {
  const before = JSON.stringify(legacy);
  const brief = reportBriefing(legacy.content);
  assert.ok(brief.summary.length <= 360);
  assert.ok(brief.legacy_excerpt);
  assert.equal(JSON.stringify(legacy), before);
  assert.ok(legacy.content.findings.length >= 8);
  const listings = reportOpportunities(legacy.content);
  assert.ok(listings.length <= 3);
  assert.equal(listings[0].alert_decision, undefined);
  assert.equal(listings[0].estimated_parts_cost_available, false);
});

test("a structured briefing and human finding reuse the analysis output", () => {
  const briefing = { headline: "Check repair scope", summary: "Extra defects need checking.", attention: [] };
  assert.equal(reportBriefing({ briefing }).summary, briefing.summary);
  assert.equal(discoveryBrief({ title: "Long technical title", human_title: "Hidden repair cost", practical_impact: "Margin may disappear.", recommended_action: "Verify the charging port." }).title, "Hidden repair cost");
});

test("report links open Summary and discovery links open the corresponding human view", () => {
  assert.equal(intelligenceRoute("?report=dec11").view, "Summary");
  assert.equal(intelligenceRoute("?intelligence=1").view, "Summary");
  assert.equal(intelligenceRoute("?report=dec11&view=technical").view, "Technical");
  const url = intelligenceLink({ discovery: "finding /22" });
  assert.equal(intelligenceRoute(new URL(url, "https://notifierr.example").search).discovery, "finding /22");
  assert.equal(intelligenceRoute("?discovery=one&view=technical").view, "Discoveries");
  assert.equal(intelligenceRoute("?view=unsupported").view, "Summary");
});

test("unknown estimates stay unknown, zero floors and eligibility stay explicit", () => {
  const [item] = reportOpportunities({ opportunities: [{ estimated_profit: null, profit_low: 0, profit_high: 500, alert_decision: { eligible: false } }] });
  assert.equal(item.estimated_profit_available, false);
  assert.equal(item.profit_low, 0);
  assert.equal(item.alert_decision.eligible, false);
  assert.equal(item.profit_high, 500);
});
