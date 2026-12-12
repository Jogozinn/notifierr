"""Small deterministic projections of shared research; never another AI execution."""

import re


def excerpt(value, limit):
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if len(text) <= limit:
        return text
    head = text[: limit - 1]
    sentence = re.search(r"^(.+[.!?])\s", head)
    return sentence.group(1) if sentence else head.rsplit(" ", 1)[0] + "…"


def briefing_for(content):
    if content.get("briefing"):
        return content["briefing"]
    return {
        "headline": "Your daily intelligence",
        "summary": excerpt(
            content.get("conclusion")
            or "AI research has not completed. Current conclusions are unavailable.",
            360,
        ),
        "market_observation": excerpt(content.get("search_assessment"), 170),
        "attention": [],
        "uncertainty": "Partial evidence; see Technical for data limits."
        if content.get("incomplete")
        else "Modeled estimates need listing and repair verification.",
        "notification": excerpt(
            content.get("conclusion")
            or "Research is incomplete. Check scanner and delivery health.",
            170,
        ),
        "legacy_excerpt": True,
    }


def finding_brief(finding):
    return {
        "title": finding.get("human_title") or excerpt(finding.get("title"), 80),
        "impact": finding.get("practical_impact")
        or excerpt(finding.get("evidence"), 170),
        "action": finding.get("recommended_action")
        or excerpt(finding.get("recommendation"), 150),
    }


def report_notice(content, report_id, title):
    brief = briefing_for(content)
    prefix = "Partial review. " if content.get("incomplete") else ""
    return {
        "title": "Notifierr · " + excerpt(brief.get("headline") or title, 90),
        "body": prefix + excerpt(brief.get("notification") or brief["summary"], 180),
        "url": "/?report=" + report_id,
        "tag": "notifierr-daily-" + report_id,
        "tier": "DAILY",
    }


def priority(finding):
    return {"routine": 0, "notable": 1, "urgent": 2}.get(finding.get("significance"), 0)
