export const INTELLIGENCE_VIEWS = ["Summary", "Discoveries", "History", "Technical"];

export function intelligenceRoute(search = "") {
  const params = new URLSearchParams(search);
  const discovery = params.get("discovery") || "";
  const requested = params.get("view");
  return {
    report: params.get("report") || "",
    discovery,
    view: discovery ? "Discoveries" : INTELLIGENCE_VIEWS.find(v => v.toLowerCase() === requested) || "Summary",
    open: params.has("report") || params.has("intelligence") || Boolean(discovery),
  };
}

export function intelligenceLink({ report = "", discovery = "", view = "Summary" } = {}) {
  const params = new URLSearchParams();
  if (discovery) params.set("discovery", discovery);
  else if (report) params.set("report", report);
  else params.set("intelligence", "1");
  if (!discovery && view !== "Summary") params.set("view", view.toLowerCase());
  return `/?${params}`;
}

export function excerpt(value, limit = 180) {
  const text = String(value || "").replace(/\s+/g, " ").trim();
  if (text.length <= limit) return text;
  const head = text.slice(0, limit - 1);
  const sentence = /^(.+[.!?])\s/.exec(head);
  return sentence ? sentence[1] : `${head.slice(0, head.lastIndexOf(" ")) || head}…`;
}

export function reportBriefing(report = {}) {
  return report.briefing || {
    headline: "Your daily intelligence",
    summary: excerpt(report.conclusion || "AI research has not completed. Current conclusions are unavailable.", 360),
    market_observation: excerpt(report.search_assessment, 170),
    attention: [],
    uncertainty: report.incomplete ? "Partial evidence; see Technical for data limits." : "Modeled estimates need listing and repair verification.",
    legacy_excerpt: true,
  };
}

export function discoveryBrief(finding = {}) {
  return {
    title: finding.human_title || excerpt(finding.title, 80),
    impact: finding.practical_impact || excerpt(finding.evidence, 170),
    action: finding.recommended_action || excerpt(finding.recommendation, 150),
  };
}

export function reportOpportunities(report = {}) {
  return (report.opportunities || []).slice(0, 3).map(item => ({
    ...item,
    // Old sparse reports must not acquire fictional zero costs or current eligibility.
    estimated_parts_cost_available: item.estimated_parts_cost_available ?? (item.estimated_parts_cost != null),
    estimated_profit_available: item.estimated_profit_available ?? (item.estimated_profit != null),
    manual_review_needed: item.manual_review_needed ?? true,
  }));
}

export function listingLink(id) {
  const match = /^v1\|(\d+)\|/.exec(id || "");
  return match ? `https://www.ebay.com/itm/${match[1]}` : null;
}
