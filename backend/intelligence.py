"""Durable research history and reports. AI proposes; deterministic scoring is untouched."""

from __future__ import annotations

import json
import os
import secrets
import re
import socket
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .research_identity import evidence_hash
from .intelligence_presentation import (
    briefing_for,
    finding_brief,
    priority,
    report_notice,
)

LEASE_SECONDS = 2700
HOST_CONTACT_SECONDS = 2700
EASTERN = ZoneInfo("America/New_York")


def utcnow():
    return datetime.now(timezone.utc)


def parse(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def dump(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def review_digest(snapshot):
    return evidence_hash(
        [{k: r[k] for k in ("record_key", "content_hash")} for r in snapshot["records"]]
    )


def rows(storage, sql, params=()):
    with storage.connect() as connection:
        return [dict(r) for r in connection.execute(sql, params).fetchall()]


def write(storage, sql, params=()):
    with storage.connect() as connection:
        return connection.execute(sql, params).rowcount


def public_run(row):
    return {
        k: row.get(k)
        for k in (
            "id",
            "model",
            "status",
            "started_at",
            "heartbeat_at",
            "finished_at",
            "error",
        )
    }


def finding_rows(storage, user_id, limit=200):
    records = [
        {**r, "finding": json.loads(r["payload_json"])}
        for r in rows(
            storage,
            "SELECT * FROM intelligence_findings WHERE user_id=? ORDER BY last_seen_at DESC LIMIT ?",
            (user_id, limit),
        )
    ]
    validations = rows(
        storage,
        "SELECT finding_id,payload_json,created_at FROM intelligence_finding_events WHERE user_id=? AND change LIKE 'validation_%' ORDER BY created_at DESC LIMIT 500",
        (user_id,),
    )
    latest = {}
    for event in validations:
        latest.setdefault(
            event["finding_id"],
            json.loads(event["payload_json"]).get("research_validation"),
        )
    for record in records:
        if latest.get(record["id"]):
            record["finding"]["research_validation"] = latest[record["id"]]
    return records


def host_health(storage, user_id, now=None):
    now = now or utcnow()
    contact = storage.get_worker_lease(f"intelligence-host:{int(user_id)}")
    last = parse(contact["heartbeat_at"]) if contact else None
    overdue = bool(last and (now - last).total_seconds() >= HOST_CONTACT_SECONDS)
    return {
        "state": "overdue"
        if overdue
        else "recent_contact"
        if last
        else "not_configured",
        "last_contact_at": last.isoformat() if last else None,
        "overdue_after_seconds": HOST_CONTACT_SECONDS,
        "expected_interval_seconds": 900,
        "monitored_by": "hosted scanner; independent of Windows",
        "interpretation": "Recent authenticated contact is observed, not continuous host uptime. Missing contact can mean sleep, connectivity or task failure.",
    }


def operational_checkpoints(storage, user_id, now=None):
    """Evaluate persisted execution history, never a simulated passage of time."""
    now = now or utcnow()
    uid = int(user_id)
    local = now.astimezone(EASTERN)
    day = local.date().isoformat()
    due = local.replace(hour=8, minute=0, second=0, microsecond=0)
    daily = rows(
        storage,
        "SELECT event_key,channel,status,created_at,updated_at FROM intelligence_notices WHERE user_id=? AND event_key=? AND channel LIKE 'push:%'",
        (uid, "daily:" + day),
    )
    accepted = [
        n
        for n in daily
        if n["status"] == "accepted"
        and parse(n["created_at"]) >= due
        and parse(n["updated_at"]) >= due
    ]
    daily_state = (
        "verified_provider_dispatch"
        if accepted and (parse(accepted[0]["updated_at"]) - due).total_seconds() <= 1260
        else "late_provider_dispatch"
        if accepted
        else "pending_time"
        if local < due
        else "awaiting_dispatch"
    )
    daily_result = {
        "state": daily_state,
        "report_day": day,
        "due_at": due.isoformat(),
        "accepted_at": accepted[0]["updated_at"] if accepted else None,
        "phone_display_verified": False,
        "basis": "Persisted daily:<Eastern date> push notice; operator preview notices are excluded",
    }
    host = storage.get_worker_lease(f"intelligence-host:{uid}")
    chosen = rows(
        storage,
        "SELECT payload_json FROM intelligence_notices WHERE user_id=? AND event_key LIKE 'checkpoint:baseline:%' AND channel='in_app' ORDER BY created_at DESC LIMIT 1",
        (uid,),
    )
    baseline = (
        parse(json.loads(chosen[0]["payload_json"])["baseline_at"])
        if chosen
        else parse(host["acquired_at"])
        if host
        else None
    )
    soak = {
        "state": "not_started" if not baseline else "pending_history",
        "baseline_at": baseline.isoformat() if baseline else None,
        "required_observed_hours": 24,
    }
    if baseline:
        observation_end = min(now, baseline + timedelta(hours=24, minutes=21))
        cycles = sorted(
            [
                c
                for c in storage.list_scan_cycles(limit=500)
                if c.get("mode") in {"shared_background", "local_background"}
                and c.get("started_at")
                and baseline <= parse(c["started_at"]) <= observation_end
            ],
            key=lambda c: c["started_at"],
        )
        finished = [
            c for c in cycles if c.get("finished_at") and parse(c["finished_at"]) <= now
        ]
        first = parse(cycles[0]["started_at"]) if cycles else None
        last = parse(finished[-1]["finished_at"]) if finished else None
        gaps = [
            (parse(b["started_at"]) - parse(a["started_at"])).total_seconds()
            for a, b in zip(cycles, cycles[1:])
        ]
        duration = (last - first).total_seconds() if first and last else 0
        failed = sum(c.get("status") not in {"completed", "started"} for c in cycles)
        executions = rows(
            storage,
            "SELECT request_key,status,started_at,finished_at FROM intelligence_runs WHERE user_id=? AND started_at>=? AND started_at<=? AND finished_at<=? ORDER BY started_at",
            (
                uid,
                baseline.isoformat(),
                min(now, baseline + timedelta(hours=24)).isoformat(),
                now.isoformat(),
            ),
        )
        scheduled_slots = {
            re.match(
                r"^(\d{4}-\d\d-\d\d-[0-3]|scheduled:\d{8}T\d{6}Z:\d+)(?::retry:[a-f0-9]+)*$",
                r["request_key"],
            ).group(1)
            for r in executions
            if r["status"] in {"completed", "no_changes"}
            and re.match(
                r"^(\d{4}-\d\d-\d\d-[0-3]|scheduled:\d{8}T\d{6}Z:\d+)(?::retry:[a-f0-9]+)*$",
                r["request_key"],
            )
        }
        elapsed = (now - baseline).total_seconds()
        complete_history = bool(
            first
            and last
            and elapsed >= 86400
            and duration >= 86400
            and (first - baseline).total_seconds() <= 1260
        )
        state = (
            "pending_time"
            if elapsed < 86400
            else "insufficient_history"
            if not complete_history
            else "attention_required"
            if failed or max(gaps, default=0) > 1260 or len(scheduled_slots) < 4
            else "verified_execution_history"
        )
        soak.update(
            state=state,
            first_observed_cycle_at=first.isoformat() if first else None,
            last_observed_cycle_at=last.isoformat() if last else None,
            observed_hours=round(duration / 3600, 3),
            background_cycles=len(cycles),
            failed_or_skipped_cycles=failed,
            max_start_gap_seconds=max(gaps, default=0),
            successful_scheduled_ai_slots=len(scheduled_slots),
            history_limit=500,
            interpretation="Background execution plus four distinct scheduled AI slots; manual scans/reviews do not substitute. This does not prove continuous phone display or uninterrupted host uptime.",
        )
    recorded = rows(
        storage,
        "SELECT event_key,payload_json,created_at FROM intelligence_notices WHERE user_id=? AND channel='in_app' AND event_key LIKE 'checkpoint:%' ORDER BY created_at DESC LIMIT 10",
        (uid,),
    )
    return {
        "observed_at": now.isoformat(),
        "daily": daily_result,
        "soak": soak,
        "recorded": [
            {
                "event_key": r["event_key"],
                "created_at": r["created_at"],
                "evidence": json.loads(r["payload_json"]),
            }
            for r in recorded
        ],
    }


def record_operational_checkpoints(runtime, uid, now):
    checkpoint = operational_checkpoints(runtime.storage, uid, now)
    for kind, condition in (
        ("daily", "verified_provider_dispatch"),
        ("soak", "verified_execution_history"),
    ):
        evidence = checkpoint[kind]
        if evidence["state"] != condition and not (
            kind == "soak" and evidence["state"] == "attention_required"
        ):
            continue
        identity = evidence.get("report_day") or evidence["baseline_at"]
        write(
            runtime.storage,
            "INSERT INTO intelligence_notices (id,user_id,event_key,channel,status,payload_json,next_attempt_at,created_at,updated_at) VALUES (?,?,?,'in_app','recorded',?,?,?,?) ON CONFLICT(user_id,event_key,channel) DO NOTHING",
            (
                uuid.uuid4().hex,
                uid,
                "checkpoint:" + kind + ":" + identity,
                dump(evidence),
                now.isoformat(),
                now.isoformat(),
                now.isoformat(),
            ),
        )


def health(storage, user_id, now=None):
    now = now or utcnow()
    recent = rows(
        storage,
        "SELECT id,model,status,started_at,heartbeat_at,finished_at,error FROM intelligence_runs WHERE user_id=? ORDER BY started_at DESC LIMIT 20",
        (user_id,),
    )
    last = next((r for r in recent if r["status"] in {"completed", "no_changes"}), None)
    latest = recent[0] if recent else None
    expired = bool(
        latest
        and latest["status"] == "running"
        and (now - parse(latest["heartbeat_at"])).total_seconds() >= LEASE_SECONDS
    )
    stale = not last or (now - parse(last["finished_at"])).total_seconds() > 8 * 3600
    return {
        "state": "running"
        if latest
        and latest["status"] == "running"
        and (now - parse(latest["heartbeat_at"])).total_seconds() < LEASE_SECONDS
        else "stale"
        if stale
        else "degraded"
        if expired or (latest and latest["status"] == "failed")
        else "healthy",
        "stale": stale,
        "last_success_at": last["finished_at"] if last else None,
        "latest_run": public_run(latest) if latest else None,
        "recent_runs": [public_run(r) for r in recent],
        "host": host_health(storage, user_id, now),
    }


def operational_summary(storage, user_id, now=None):
    now = now or utcnow()
    cutoff = (now - timedelta(hours=24)).isoformat()
    cycles = [
        r
        for r in storage.list_scan_cycles(limit=500)
        if r.get("mode") in {"shared_background", "local_background"}
        and cutoff <= r.get("started_at", "") <= now.isoformat()
    ]
    buckets = Counter()
    for r in cycles:
        buckets.update(r.get("final_bucket_counts") or {})
    reasons = rows(
        storage,
        "SELECT status,failure_category,COUNT(*) AS count FROM notification_attempts WHERE user_id=? AND created_at>=? AND created_at<=? GROUP BY status,failure_category",
        (user_id, cutoff, now.isoformat()),
    )
    return {
        "period_start": cutoff,
        "period_end": now.isoformat(),
        "background_cycles": len(cycles),
        "cycle_outcomes": dict(Counter(r["status"] for r in cycles)),
        "new_listings": sum(r.get("new_items_found") or 0 for r in cycles),
        "scoring_operations": sum(r.get("items_scored") or 0 for r in cycles),
        "classification_counts": dict(buckets),
        "alerts_attempted": sum(r.get("alerts_attempted") or 0 for r in cycles),
        "alerts_sent": sum(r.get("alerts_sent") or 0 for r in cycles),
        "notification_outcomes": reasons,
        "limitations": [
            "Scoring operations include rescoring; classification counts are not unique listing counts.",
            "The latest 500 background/manual cycle records bound this summary; missing time coverage must be disclosed.",
        ],
    }


CURRENT_FIELDS = (
    "item_id",
    "title",
    "raw_description",
    "item_url",
    "model",
    "storage_capacity",
    "seller_username",
    "seller_feedback_score",
    "seller_feedback_percentage",
    "price",
    "shipping",
    "total_cost",
    "score",
    "status",
    "user_status",
    "user_note",
    "hard_reject_flags",
    "risk_flags",
    "positive_flags",
    "item_type",
    "item_type_reason",
    "listing_classification_flags",
    "whole_phone_confidence_passed",
    "has_repair_issue",
    "estimated_parts_cost",
    "estimated_parts_cost_available",
    "parts_pricing_status",
    "parts_pricing_note",
    "estimated_profit",
    "estimated_profit_available",
    "profit_low",
    "profit_mid",
    "profit_high",
    "resale_value",
    "resale_confidence",
    "resale_source",
    "manual_review_reason",
    "availability_status",
    "item_origin_at",
    "first_seen_at",
    "alert_decision",
    "alert_eligible",
    "alert_blocking_reasons",
    "feedback_label",
    "outcome_status",
    "actual_net_profit",
)


def build_snapshot(runtime, user, *, max_records=120, study_end=None):
    storage, user_id = runtime.storage, int(user["id"])
    current = storage.list_user_items(
        user_id,
        limit=1500,
        include_ignored=True,
        include_stale=False,
        source_max_age_hours=48,
    )
    decorated = runtime._decorate_dashboard_items(user, current)
    candidates = []
    for item in decorated:
        facts = {k: item.get(k) for k in CURRENT_FIELDS}
        facts["raw_description"] = str(facts.get("raw_description") or "")[:4000]
        candidates.append(
            {
                "record_key": "current:" + str(item["item_id"]),
                "source": "current",
                "item_id": item["item_id"],
                "evidence": facts,
            }
        )
    archived = rows(
        storage,
        "SELECT re.item_id,re.evidence_json,re.interesting FROM research_evidence re LEFT JOIN intelligence_evidence ie ON ie.user_id=re.user_id AND ie.record_key='archive:'||re.item_id WHERE re.user_id=? AND (ie.record_key IS NULL OR re.updated_at>COALESCE(ie.observed_at,ie.reviewed_at)) ORDER BY re.interesting DESC,re.updated_at DESC LIMIT 2000",
        (user_id,),
    )
    for item in archived:
        candidates.append(
            {
                "record_key": "archive:" + item["item_id"],
                "source": "archive",
                "item_id": item["item_id"],
                "evidence": json.loads(item["evidence_json"]),
            }
        )
    reviewed = {
        r["record_key"]: r["content_hash"]
        for r in rows(
            storage,
            "SELECT record_key,content_hash FROM intelligence_evidence WHERE user_id=?",
            (user_id,),
        )
    }
    changed = []
    for row in candidates:
        row["content_hash"] = evidence_hash(row["evidence"])
        if reviewed.get(row["record_key"]) != row["content_hash"]:
            changed.append(row)
        else:
            # A retention/export timestamp change is an observation, not an AI review.
            write(
                storage,
                "UPDATE intelligence_evidence SET observed_at=? WHERE user_id=? AND record_key=?",
                (utcnow().isoformat(), user_id, row["record_key"]),
            )
    # Keep current listings ahead of archival backlog; expose sampling explicitly.
    current_changed = [r for r in changed if r["source"] == "current"]
    historic_changed = [r for r in changed if r["source"] == "archive"]
    archive_reserve = min(40, max_records // 3)
    current_selected = current_changed[: max_records - archive_reserve]
    selected = (
        current_selected + historic_changed[: max_records - len(current_selected)]
    )
    study_end = study_end or utcnow()
    since = (study_end - timedelta(hours=24)).isoformat()
    traces = rows(
        storage,
        "SELECT t.trace_json,t.scan_cycle_id,m.marketplace_item_id AS item_id FROM listing_decision_traces t JOIN marketplace_items m ON m.id=t.marketplace_item_id WHERE t.user_id=? AND t.created_at>=? AND t.created_at<=? ORDER BY t.id DESC LIMIT 1000",
        (user_id, since, study_end.isoformat()),
    )
    # Traces are already compact deterministic decision evidence, not replayed scores.
    traces = [
        {
            "item_id": r["item_id"],
            "scan_cycle_id": r["scan_cycle_id"],
            "trace": json.loads(r["trace_json"]),
        }
        for r in traces
    ]
    eligible = [
        r for r in traces if (r["trace"].get("alert_decision") or {}).get("eligible")
    ]
    trace_audit = {
        "trace_count": len(traces),
        "eligible_at_scoring_count": len(eligible),
        "eligible_at_scoring_listing_ids": sorted({r["item_id"] for r in eligible}),
        "blocking_reason_counts": dict(
            Counter(
                reason
                for r in traces
                for reason in (r["trace"].get("alert_decision") or {}).get(
                    "blocking_reasons", []
                )
            )
        ),
        "limitation": "Eligibility at scoring is distinct from delivery readiness, user delivery policy and a final availability check.",
    }
    keywords = [
        r["keyword"]
        for r in storage.list_user_keywords(user_id)
        if r.get("enabled", True)
    ]
    search_yield = (
        rows(
            storage,
            "SELECT keyword,COUNT(*) AS executions,SUM(items_returned) AS returned_results,SUM(unique_new_items) AS attributed_new_items,SUM(viable_whole_phones) AS viable_whole_phones,SUM(alert_eligible_count) AS eligible_count,SUM(alert_count) AS alert_count,SUM(component_count) AS component_count,SUM(needs_data_count) AS needs_data_count FROM shared_scan_searches WHERE created_at>=? AND created_at<=? AND keyword IN ("
            + ",".join("?" for _ in keywords)
            + ") GROUP BY keyword",
            (since, study_end.isoformat(), *keywords),
        )
        if keywords
        else []
    )
    delivery_evidence = rows(
        storage,
        "SELECT item_id,status,failure_category,notification_tier,COUNT(*) AS count FROM notification_attempts WHERE user_id=? AND created_at>=? AND created_at<=? GROUP BY item_id,status,failure_category,notification_tier LIMIT 2000",
        (user_id, since, study_end.isoformat()),
    )
    prior = finding_rows(storage, user_id)
    return {
        "schema": 1,
        "records": selected,
        "previous_findings": [
            {
                "finding_key": r["finding_key"],
                "status": r["status"],
                "revision": r["revision"],
                "finding": r["finding"],
            }
            for r in prior
        ],
        "decision_traces_last_24h": traces,
        "trace_audit": trace_audit,
        "search_yield": search_yield,
        "search_coverage": search_research_context(
            runtime, user_id, keywords, since, study_end.isoformat()
        ),
        "configured_keywords": keywords,
        "delivery_evidence": delivery_evidence,
        "operations": operational_summary(storage, user_id, study_end),
        "current_operations": current_operational_context(runtime, user),
        "coverage": {
            "current_records_available": len(current),
            "archive_records_available_bounded": len(archived),
            "changed_records": len(changed),
            "selected_records": len(selected),
            "deferred_records": len(changed) - len(selected),
            "current_limit": 1500,
            "archive_limit": 2000,
            "trace_limit": 1000,
            "description_excerpt_limit": 4000,
        },
        "baselines": {
            "repair": runtime.repair_values,
            "resale": runtime.resale_research,
            "rules": runtime.scoring_rules,
        },
    }


def search_research_context(runtime, uid, configured, since, until):
    """Observe overlap in already-returned results; never issue extra marketplace searches."""
    rotations = {
        f"{model} {phrase}"
        for model in getattr(runtime, "ROTATING_SEARCH_MODELS", ())
        for phrase in getattr(runtime, "ROTATING_SEARCH_PHRASES", ())
    }
    all_allowed = sorted(set(configured) | rotations)
    allowed = all_allowed[:400]
    if not allowed:
        return {"queries": [], "observed_result_limit": 10000, "truncated": False}
    placeholders = ",".join("?" for _ in allowed)
    observed = rows(
        runtime.storage,
        "SELECT DISTINCT s.keyword,r.marketplace_item_id FROM shared_scan_searches s JOIN shared_scan_results r ON r.scan_search_id=s.id JOIN marketplace_items m ON m.marketplace_item_id=r.marketplace_item_id AND m.marketplace=r.marketplace JOIN user_item_states u ON u.marketplace_item_id=m.id AND u.user_id=? WHERE s.created_at>=? AND s.created_at<=? AND s.keyword IN ("
        + placeholders
        + ") ORDER BY s.keyword,r.marketplace_item_id LIMIT 10001",
        (uid, since, until, *allowed),
    )
    truncated = len(observed) > 10000
    grouped = {}
    for record in observed[:10000]:
        grouped.setdefault(record["keyword"], set()).add(record["marketplace_item_id"])
    summaries = []
    for keyword, identifiers in grouped.items():
        others = set().union(*(v for k, v in grouped.items() if k != keyword))
        summaries.append(
            {
                "keyword": keyword,
                "kind": "configured"
                if keyword in configured
                else "public_system_rotation",
                "observed_distinct_owner_listings": len(identifiers),
                "observed_only_for_this_query": len(identifiers - others),
                "overlapping_owner_listings": len(identifiers & others),
            }
        )
    return {
        "queries": summaries,
        "observed_distinct_owner_listings": len(set().union(*grouped.values()))
        if grouped
        else 0,
        "observed_result_limit": 10000,
        "truncated": truncated,
        "allowed_query_limit": 400,
        "deferred_query_names": max(0, len(all_allowed) - 400),
        "scope": "Owner-associated results already returned by configured and public rotating queries. Query caps, retained-result coverage and timing constrain these observations; this is not marketplace recall or a counterfactual search-removal experiment.",
    }


def current_operational_context(runtime, user):
    """Current recovery evidence must accompany historical incident counts."""
    uid, now = int(user["id"]), utcnow()
    devices = runtime.storage.list_push_subscriptions(uid)
    active = sum(bool(d.get("enabled")) for d in devices)
    accepted = rows(
        runtime.storage,
        "SELECT MAX(created_at) AS last_at FROM push_delivery_attempts WHERE user_id=? AND status='accepted'",
        (uid,),
    )
    cycle = runtime.storage.latest_successful_scan_cycle_for_modes(
        ["shared_background", "local_background"]
    )
    n = runtime._resolve_effective_user_settings(user).notification_settings
    return {
        "observed_at": now.isoformat(),
        "active_push_devices": active,
        "research_host": host_health(runtime.storage, uid, now),
        "push_enabled": n.get("push_enabled", True),
        "push_reenrollment_required": bool(
            not active and any(d.get("invalidated_at") for d in devices)
        ),
        "last_push_provider_acceptance_at": accepted[0]["last_at"]
        if accepted
        else None,
        "provider_acceptance_is_phone_display_proof": False,
        "discord_available": bool(
            n.get("discord_enabled") and n.get("webhook_configured")
        ),
        "last_background_success_at": cycle.get("finished_at") if cycle else None,
        "scanner_overdue": not cycle
        or (now - parse(cycle["finished_at"])).total_seconds() > 1260,
        "interpretation": "Historical skips are not evidence of a current outage. Do not ask to renew an enrolled working device solely because historical attempts failed. Accepted pushes demonstrate provider dispatch, not phone display.",
    }


def start_run(
    runtime, user, request_key, model, study_end=None, historical_context=None
):
    storage, uid, now, run_id = (
        runtime.storage,
        int(user["id"]),
        utcnow(),
        uuid.uuid4().hex,
    )
    existing = rows(
        storage,
        "SELECT * FROM intelligence_runs WHERE user_id=? AND request_key=?",
        (uid, request_key),
    )
    if existing:
        if (
            existing[0]["status"] == "running"
            and (now - parse(existing[0]["heartbeat_at"])).total_seconds()
            > LEASE_SECONDS
        ):
            write(
                storage,
                "UPDATE intelligence_runs SET status='failed',finished_at=?,error='Execution heartbeat expired' WHERE id=? AND status='running'",
                (now.isoformat(), existing[0]["id"]),
            )
            storage.release_worker_lease(f"intelligence:{uid}", existing[0]["id"])
            existing[0]["status"] = "failed"
        return {"already_exists": True, "run": public_run(existing[0])}
    lease_name = f"intelligence:{uid}"
    if not storage.acquire_worker_lease(
        lease_name,
        run_id,
        hostname=socket.gethostname(),
        process_id=os.getpid(),
        now=now.isoformat(),
        expires_at=(now + timedelta(seconds=LEASE_SECONDS)).isoformat(),
    ):
        return {"busy": True}
    try:
        # Expired executions remain visible, rather than disappearing on restart.
        write(
            storage,
            "UPDATE intelligence_runs SET status='failed',finished_at=?,error='Execution heartbeat expired; recovered after restart' WHERE user_id=? AND status='running' AND heartbeat_at<?",
            (
                now.isoformat(),
                uid,
                (now - timedelta(seconds=LEASE_SECONDS)).isoformat(),
            ),
        )
        snapshot = (
            build_snapshot(runtime, user, study_end=study_end)
            if study_end
            else build_snapshot(runtime, user)
        )
        snapshot["historical_context"] = historical_context or []
        lease_token = secrets.token_urlsafe(32)
        write(
            storage,
            "INSERT INTO intelligence_runs (id,user_id,request_key,model,status,started_at,heartbeat_at,evidence_json,lease_token) VALUES (?,?,?,?,'running',?,?,?,?)",
            (
                run_id,
                uid,
                request_key,
                model,
                now.isoformat(),
                now.isoformat(),
                dump(snapshot),
                lease_token,
            ),
        )
        return {"run_id": run_id, "lease_token": lease_token, "snapshot": snapshot}
    except Exception as exc:
        try:
            write(
                storage,
                "INSERT INTO intelligence_runs (id,user_id,request_key,model,status,started_at,heartbeat_at,finished_at,evidence_json,error,lease_token) VALUES (?,?,?,?,'failed',?,?,?,'{}',?,?) ON CONFLICT(user_id,request_key) DO NOTHING",
                (
                    run_id,
                    uid,
                    request_key,
                    model,
                    now.isoformat(),
                    now.isoformat(),
                    utcnow().isoformat(),
                    type(exc).__name__,
                    secrets.token_urlsafe(32),
                ),
            )
        finally:
            storage.release_worker_lease(lease_name, run_id)
        raise


def owned_run(storage, uid, run_id, token):
    found = rows(
        storage,
        "SELECT * FROM intelligence_runs WHERE id=? AND user_id=?",
        (run_id, uid),
    )
    if (
        not found
        or not secrets.compare_digest(found[0]["lease_token"], token)
        or found[0]["status"] != "running"
    ):
        raise ValueError("Run is unavailable or no longer owned")
    if (utcnow() - parse(found[0]["heartbeat_at"])).total_seconds() > LEASE_SECONDS:
        raise ValueError("Run lease expired")
    return found[0]


def finish_run(runtime, user, run_id, token, result=None, error=None):
    storage, uid, now = runtime.storage, int(user["id"]), utcnow().isoformat()
    run = owned_run(storage, uid, run_id, token)
    snapshot = json.loads(run["evidence_json"])
    if result:
        if result.get("analysis_status") != "completed":
            error = "AI explicitly reported incomplete or failed analysis"
        elif result.get("input_digest") != review_digest(snapshot) or result.get(
            "analyzed_record_count"
        ) != len(snapshot["records"]):
            raise ValueError(
                "Analysis acknowledgement does not match supplied evidence"
            )
    available = {r["item_id"] for r in snapshot["records"]} | {
        r["item_id"] for r in snapshot["decision_traces_last_24h"]
    }
    prior = {r["finding_key"]: r for r in finding_rows(storage, uid)}
    legacy_names = {r["name"] for r in snapshot.get("historical_context", [])}
    for report in snapshot.get("historical_context", []):
        available.update(re.findall(r"v1\|\d+\|\d+", report["content"]))
    for r in prior.values():
        available.update(r["finding"].get("listing_ids", []))
    if result and not error:
        for f in result["findings"]:
            if f["kind"] not in {"system", "search"} and not f["listing_ids"]:
                raise ValueError(
                    "Listing findings require supporting listing identifiers"
                )
            if f.get("prior_report") and f["prior_report"] not in legacy_names:
                raise ValueError(
                    "Historical report citation is outside the supplied context"
                )
            if not set(f["listing_ids"]).issubset(available):
                raise ValueError(
                    "Finding references a listing outside the supplied evidence"
                )
            if (
                f["status"] == "resolved"
                and f["finding_key"] not in prior
                and not f.get("prior_report")
            ):
                raise ValueError("Only an existing finding can be resolved")
    # Findings, research cursor, and completion commit in the same transaction.
    with storage.connect() as connection:
        if result:
            result = {
                **result,
                "coverage": snapshot.get("coverage", {}),
                "operations_at_review": snapshot.get("operations", {}),
            }
        supporting_ids = {
            i for f in (result or {}).get("findings", []) for i in f["listing_ids"]
        }
        compact = {
            "schema": 1,
            "coverage": snapshot.get("coverage", {}),
            "operations": snapshot.get("operations", {}),
            "records": [
                {k: r[k] for k in ("record_key", "item_id", "content_hash")}
                for r in snapshot["records"]
            ],
            "supporting_evidence": [
                r for r in snapshot["records"] if r["item_id"] in supporting_ids
            ],
        }
        compact["trace_audit"] = snapshot.get("trace_audit", {})
        compact["search_yield"] = snapshot.get("search_yield", [])
        compact["supporting_traces"] = list(
            {
                r["item_id"]: r
                for r in reversed(snapshot["decision_traces_last_24h"])
                if r["item_id"] in supporting_ids
            }.values()
        )
        compact["historical_context"] = [
            r
            for r in snapshot.get("historical_context", [])
            if r["name"]
            in {f.get("prior_report") for f in (result or {}).get("findings", [])}
        ]
        compact["baseline_fingerprints"] = {
            k: evidence_hash(v) for k, v in snapshot.get("baselines", {}).items()
        }
        updated = connection.execute(
            "UPDATE intelligence_runs SET status=?,finished_at=?,heartbeat_at=?,result_json=?,error=?,evidence_json=? WHERE id=? AND user_id=? AND status='running' AND lease_token=?",
            (
                "failed"
                if error
                else "completed"
                if snapshot["records"]
                else "no_changes",
                now,
                now,
                dump(result or {}),
                (error or "")[:500],
                dump(compact),
                run_id,
                uid,
                token,
            ),
        )
        if not updated.rowcount:
            raise ValueError("Run was completed concurrently")
        if not error:
            record_hashes = {
                r["item_id"]: r["content_hash"] for r in snapshot["records"]
            }
            for f in (result or {}).get("findings", []):
                old = prior.get(f["finding_key"])
                identity = evidence_hash(
                    {
                        "ids": sorted(f["listing_ids"]),
                        "hashes": [
                            record_hashes.get(i, "historical")
                            for i in sorted(f["listing_ids"])
                        ],
                        "resolved": f["status"] == "resolved",
                    }
                )
                change = (
                    "new"
                    if not old
                    else "resolved"
                    if f["status"] == "resolved" and old["status"] != "resolved"
                    else "developing"
                    if identity != old["evidence_hash"]
                    else "previously_reported"
                )
                if not old and f.get("prior_report"):
                    legacy = next(
                        r["content"]
                        for r in snapshot["historical_context"]
                        if r["name"] == f["prior_report"]
                    )
                    legacy_ids = set(re.findall(r"v1\|\d+\|\d+", legacy))
                    change = (
                        "resolved"
                        if f["status"] == "resolved"
                        else "developing"
                        if set(f["listing_ids"]) - legacy_ids
                        else "previously_reported"
                    )
                finding_id = old["id"] if old else uuid.uuid4().hex
                if change != "previously_reported" or not old:
                    connection.execute(
                        "INSERT INTO intelligence_findings (id,user_id,finding_key,title,kind,status,confidence,first_seen_at,last_seen_at,revision,evidence_hash,payload_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(user_id,finding_key) DO UPDATE SET title=excluded.title,kind=excluded.kind,status=excluded.status,confidence=excluded.confidence,last_seen_at=excluded.last_seen_at,revision=excluded.revision,evidence_hash=excluded.evidence_hash,payload_json=excluded.payload_json",
                        (
                            finding_id,
                            uid,
                            f["finding_key"],
                            f["title"],
                            f["kind"],
                            change,
                            f["confidence"],
                            old["first_seen_at"] if old else now,
                            now,
                            (old["revision"] + 1) if old else 1,
                            identity,
                            dump(f),
                        ),
                    )
                    connection.execute(
                        "INSERT INTO intelligence_finding_events (id,user_id,finding_id,run_id,change,payload_json,created_at) VALUES (?,?,?,?,?,?,?)",
                        (
                            uuid.uuid4().hex,
                            uid,
                            finding_id,
                            run_id,
                            change,
                            dump(f),
                            now,
                        ),
                    )
                else:
                    connection.execute(
                        "UPDATE intelligence_findings SET last_seen_at=?,status=CASE WHEN status='resolved' THEN status ELSE 'previously_reported' END WHERE id=?",
                        (now, finding_id),
                    )
            for r in snapshot["records"]:
                connection.execute(
                    "INSERT INTO intelligence_evidence (user_id,record_key,content_hash,reviewed_at,observed_at,run_id) VALUES (?,?,?,?,?,?) ON CONFLICT(user_id,record_key) DO UPDATE SET content_hash=excluded.content_hash,reviewed_at=excluded.reviewed_at,observed_at=excluded.observed_at,run_id=excluded.run_id",
                    (uid, r["record_key"], r["content_hash"], now, now, run_id),
                )
    storage.release_worker_lease(f"intelligence:{uid}", run_id)
    return {"run_id": run_id, "status": "failed" if error else "completed"}


def invalidate_unanalyzed_run(runtime, user, run_id, reason):
    """Owner correction for a false completion; preserve execution and derived rows."""
    uid = int(user["id"])
    with runtime.storage.connect() as connection:
        found = connection.execute(
            "SELECT status FROM intelligence_runs WHERE id=? AND user_id=?",
            (run_id, uid),
        ).fetchone()
        if not found or found["status"] not in {"completed", "no_changes"}:
            raise ValueError("Only a completed execution can be invalidated")
        events = connection.execute(
            "SELECT id FROM intelligence_finding_events WHERE run_id=? AND user_id=? LIMIT 1",
            (run_id, uid),
        ).fetchone()
        if events:
            raise ValueError(
                "Execution has published findings; review their history before correction"
            )
        connection.execute(
            "UPDATE intelligence_runs SET status='failed',error=? WHERE id=? AND user_id=?",
            ("Owner invalidated false completion: " + reason, run_id, uid),
        )
        changed = connection.execute(
            "UPDATE intelligence_evidence SET content_hash='invalidated-unreviewed',reviewed_at='1970-01-01T00:00:00+00:00',observed_at='1970-01-01T00:00:00+00:00' WHERE run_id=? AND user_id=?",
            (run_id, uid),
        ).rowcount
    return {"run_id": run_id, "status": "failed", "evidence_requeued": changed}


def queue_notice(runtime, uid, event_key, payload, now=None):
    now = (now or utcnow()).isoformat()
    n = runtime._resolve_effective_user_settings(
        runtime.storage.get_user(uid)
    ).notification_settings
    channels = (
        [
            f"push:{r['id']}"
            for r in runtime.storage.list_push_subscriptions(uid, enabled_only=True)
        ]
        if n.get("push_enabled", True)
        else []
    )
    if n.get("discord_enabled") and n.get("webhook_configured"):
        channels.append("discord")
    channels.append(
        "in_app"
    )  # Durable warning even if every external destination is gone.
    with runtime.storage.connect() as connection:
        for channel in channels:
            connection.execute(
                "INSERT INTO intelligence_notices (id,user_id,event_key,channel,status,payload_json,next_attempt_at,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(user_id,event_key,channel) DO NOTHING",
                (
                    uuid.uuid4().hex,
                    uid,
                    event_key,
                    channel,
                    "recorded" if channel == "in_app" else "pending",
                    dump(payload),
                    now,
                    now,
                    now,
                ),
            )


def claim_deal_channels(storage, uid, event_key, item, tier, *, discord, subscriptions):
    """Claim each destination before the immediate send; a crash leaves retryable work.

    The old aggregate attempt remains for API compatibility. Its success never
    cancels the independent durable attempt for another destination.
    """
    from .push import push_payload

    now = utcnow()
    payload = push_payload(item, tier=tier)
    payload["_deal_item"] = {
        k: v
        for k, v in item.items()
        if k in CURRENT_FIELDS
        or k in {"alert_tier", "item_age_minutes", "principal_damage"}
    }
    payload["_deal_item"].pop("raw_description", None)
    channels = (["discord"] if discord else []) + [
        f"push:{s['id']}" for s in subscriptions
    ]
    claims, accepted = {}, set()
    for channel in channels:
        notice_id = uuid.uuid4().hex
        write(
            storage,
            "INSERT INTO intelligence_notices (id,user_id,event_key,channel,status,payload_json,next_attempt_at,created_at,updated_at) VALUES (?,?,?,?,'pending',?,?,?,?) ON CONFLICT(user_id,event_key,channel) DO NOTHING",
            (
                notice_id,
                uid,
                event_key,
                channel,
                dump(payload),
                now.isoformat(),
                now.isoformat(),
                now.isoformat(),
            ),
        )
        row = rows(
            storage,
            "SELECT * FROM intelligence_notices WHERE user_id=? AND event_key=? AND channel=?",
            (uid, event_key, channel),
        )[0]
        if row["status"] == "accepted":
            accepted.add(channel)
            continue
        lease = (now + timedelta(minutes=5)).isoformat()
        owned = write(
            storage,
            "UPDATE intelligence_notices SET status='sending',lease_until=?,attempts=attempts+1,updated_at=? WHERE id=? AND ((status IN ('pending','retry') AND next_attempt_at<=?) OR (status='sending' AND lease_until<=?))",
            (lease, now.isoformat(), row["id"], now.isoformat(), now.isoformat()),
        )
        if owned:
            claims[channel] = {**row, "lease_until": lease}
    return claims, accepted


def finish_deal_channel(
    storage, claim, *, accepted=False, invalid=False, provider_status=None, error=""
):
    now = utcnow()
    write(
        storage,
        "UPDATE intelligence_notices SET status=?,provider_status=?,error=?,lease_until=NULL,next_attempt_at=?,updated_at=? WHERE id=? AND status='sending' AND lease_until=?",
        (
            "accepted" if accepted else "unavailable" if invalid else "retry",
            provider_status,
            error[:500],
            (now + timedelta(minutes=2)).isoformat(),
            now.isoformat(),
            claim["id"],
            claim["lease_until"],
        ),
    )


async def dispatch_notices(runtime, now=None):
    import asyncio

    from .notifier import DiscordNotifier
    from .push import send_push_to_user

    now = now or utcnow()
    pending = rows(
        runtime.storage,
        "SELECT * FROM intelligence_notices WHERE (status IN ('pending','retry') AND next_attempt_at<=?) OR (status='sending' AND lease_until<=?) ORDER BY CASE WHEN payload_json LIKE '%\"priority\":\"urgent\"%' THEN 0 ELSE 1 END,created_at LIMIT 8",
        (now.isoformat(), now.isoformat()),
    )
    for notice in pending:
        lease = (now + timedelta(minutes=5)).isoformat()
        claimed = write(
            runtime.storage,
            "UPDATE intelligence_notices SET status='sending',lease_until=?,attempts=attempts+1,updated_at=? WHERE id=? AND ((status IN ('pending','retry') AND next_attempt_at<=?) OR (status='sending' AND lease_until<=?))",
            (lease, now.isoformat(), notice["id"], now.isoformat(), now.isoformat()),
        )
        if not claimed:
            continue
        accepted, invalid, provider_status, error = False, False, None, ""
        payload = json.loads(notice["payload_json"])
        uid = int(notice["user_id"])
        try:
            if notice["channel"].startswith("push:"):
                subscription_id = int(notice["channel"].split(":")[1])
                result = await asyncio.to_thread(
                    send_push_to_user,
                    runtime.storage,
                    runtime.settings,
                    user_id=uid,
                    item=payload.get("_deal_item", {}),
                    tier=payload.get("tier", "SYSTEM"),
                    notification_payload={
                        k: v for k, v in payload.items() if not k.startswith("_")
                    },
                    subscription_ids=[subscription_id],
                    ttl=86400 if payload.get("tier") == "DAILY" else 3600,
                )
                accepted, invalid = (
                    result.sent,
                    bool(result.disabled or not result.selected),
                )
                error = (
                    "Device re-enrollment required"
                    if invalid
                    else "Push provider did not accept dispatch"
                    if not accepted
                    else ""
                )
            elif notice["channel"] == "discord":
                resolved = runtime._resolve_effective_user_settings(
                    runtime.storage.get_user(uid)
                )
                notifier = DiscordNotifier(resolved.resolved_discord_webhook_url)
                accepted = (
                    await notifier.send_deal(payload["_deal_item"])
                    if payload.get("_deal_item")
                    else await notifier.send_message(
                        payload["title"] + "\n" + payload["body"]
                    )
                )
                provider_status = notifier.last_provider_status
                error = notifier.last_failure_category if not accepted else ""
        except Exception as exc:
            error = type(exc).__name__
        attempts = int(notice["attempts"]) + 1
        status = (
            "accepted"
            if accepted
            else "unavailable"
            if invalid
            else "failed"
            if attempts >= 6
            else "retry"
        )
        write(
            runtime.storage,
            "UPDATE intelligence_notices SET status=?,provider_status=?,error=?,lease_until=NULL,next_attempt_at=?,updated_at=? WHERE id=? AND status='sending' AND lease_until=?",
            (
                status,
                provider_status,
                error,
                (now + timedelta(seconds=min(3600, 60 * 2**attempts))).isoformat(),
                utcnow().isoformat(),
                notice["id"],
                lease,
            ),
        )


def generate_report(runtime, user, *, now=None, refresh=False, force=False):
    now, uid = now or utcnow(), int(user["id"])
    local = now.astimezone(EASTERN)
    if local.hour < 8 and not force:
        return None
    day = local.date().isoformat()
    existing = rows(
        runtime.storage,
        "SELECT * FROM intelligence_reports WHERE user_id=? AND report_day=?",
        (uid, day),
    )
    if existing and not refresh:
        return existing[0]["id"]
    latest = rows(
        runtime.storage,
        "SELECT * FROM intelligence_runs WHERE user_id=? AND status='completed' ORDER BY finished_at DESC LIMIT 1",
        (uid,),
    )
    analysis = json.loads(latest[0]["result_json"]) if latest else {}
    previous = rows(
        runtime.storage,
        "SELECT updated_at FROM intelligence_reports WHERE user_id=? AND report_day<? ORDER BY report_day DESC LIMIT 1",
        (uid, day),
    )
    since = (
        previous[0]["updated_at"]
        if previous
        else (now - timedelta(hours=24)).isoformat()
    )
    changes = rows(
        runtime.storage,
        "SELECT finding_id,change,created_at,run_id,payload_json FROM intelligence_finding_events WHERE user_id=? AND created_at>? AND created_at<=? ORDER BY created_at DESC LIMIT 500",
        (uid, since, now.isoformat()),
    )
    journal = finding_rows(runtime.storage, uid, 200)
    current_findings = {r["id"]: r for r in journal}
    notable = {}
    for event in changes:
        finding = json.loads(event["payload_json"])
        current = current_findings.get(event["finding_id"])
        if (
            not current
            or current["status"] == "resolved"
            or event["change"] not in {"new", "developing"}
            or not priority(finding)
        ):
            continue
        previous_event = notable.get(event["finding_id"])
        if previous_event and priority(previous_event["finding"]) >= priority(finding):
            continue
        notable[event["finding_id"]] = {
            "id": event["finding_id"],
            "finding": finding,
            "source_run_id": event["run_id"],
            "observed_at": event["created_at"],
            "status": current["status"],
        }
    changed = sorted(
        notable.values(),
        key=lambda r: (priority(r["finding"]), r["observed_at"]),
        reverse=True,
    )
    ai_health = health(runtime.storage, uid, now)
    opportunities = [
        r
        for r in runtime._decorate_dashboard_items(
            user,
            runtime.storage.list_user_items(
                uid, limit=500, include_stale=False, source_max_age_hours=36
            ),
        )
        if (r.get("alert_decision") or {}).get("eligible")
    ]
    opportunities.sort(
        key=lambda r: float(r.get("estimated_profit") or 0), reverse=True
    )
    content = {
        "generated_at": now.isoformat(),
        "timezone": "America/New_York",
        "conclusion": analysis.get("daily_conclusion")
        or "AI analysis has not completed. No conclusion about missed opportunities or market direction is available; this report is incomplete.",
        "incomplete": bool(
            ai_health["stale"]
            or not latest
            or ai_health["state"] == "degraded"
            or analysis.get("coverage", {}).get("deferred_records", 0) > 0
        ),
        "ai_health": ai_health,
        "operations": operational_summary(runtime.storage, uid, now),
        "current_operations": current_operational_context(runtime, user),
        "coverage": analysis.get("coverage", {}),
        "briefing": analysis.get("briefing"),
        "analysis_run_id": latest[0]["id"] if latest else None,
        "changes_since": since,
        "daily_discoveries": [
            {
                **r["finding"],
                "id": r["id"],
                "status": r["status"],
                "source_run_id": r["source_run_id"],
                "observed_at": r["observed_at"],
                "brief": finding_brief(r["finding"]),
            }
            for r in changed[:3]
        ],
        "opportunities": [
            {
                k: r.get(k)
                for k in (
                    "item_id",
                    "title",
                    "item_url",
                    "estimated_profit",
                    "profit_low",
                    "profit_mid",
                    "profit_high",
                    "estimated_profit_available",
                    "model",
                    "storage_capacity",
                    "image_url",
                    "price",
                    "shipping",
                    "total_cost",
                    "estimated_parts_cost",
                    "estimated_parts_cost_available",
                    "parts_pricing_status",
                    "parts_pricing_label",
                    "resale_value",
                    "resale_confidence",
                    "alert_decision",
                    "alert_tier",
                    "availability_status",
                    "manual_review_needed",
                    "score",
                    "status",
                    "manual_review_reason",
                )
            }
            for r in opportunities[:3]
        ],
        "findings": [
            {
                **r["finding"],
                "id": r["id"],
                "status": r["status"],
                "revision": r["revision"],
            }
            for r in journal[:50]
        ],
        "limitations": analysis.get("limitations", []),
        "proposed_improvements": analysis.get("proposed_improvements", []),
        "alert_investigation": analysis.get("alert_investigation", "Not analyzed."),
        "search_assessment": analysis.get("search_assessment", "Not analyzed."),
        "analysis_completed_at": latest[0]["finished_at"] if latest else None,
        "notification_status": {
            "active_push_devices": len(
                runtime.storage.list_push_subscriptions(uid, enabled_only=True)
            ),
            "provider_acceptance_is_phone_display_proof": False,
        },
    }
    content["briefing"] = briefing_for(content)
    report_id = existing[0]["id"] if existing else uuid.uuid4().hex
    title = "Notifierr daily intelligence · " + day
    write(
        runtime.storage,
        "INSERT INTO intelligence_reports (id,user_id,report_day,title,content_json,created_at,updated_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT(user_id,report_day) DO UPDATE SET content_json=excluded.content_json,updated_at=excluded.updated_at",
        (report_id, uid, day, title, dump(content), now.isoformat(), now.isoformat()),
    )
    return report_id


def queue_daily_report(runtime, user, now):
    """Delivery is independent of review/report generation, including early previews."""
    if now.astimezone(EASTERN).hour < 8:
        return None
    day = now.astimezone(EASTERN).date().isoformat()
    if rows(
        runtime.storage,
        "SELECT id FROM intelligence_notices WHERE user_id=? AND event_key=? LIMIT 1",
        (user["id"], "daily:" + day),
    ):
        return None
    report_id = generate_report(runtime, user, now=now, refresh=True)
    saved = rows(
        runtime.storage,
        "SELECT title,content_json FROM intelligence_reports WHERE id=? AND user_id=?",
        (report_id, user["id"]),
    )[0]
    queue_notice(
        runtime,
        user["id"],
        "daily:" + day,
        report_notice(json.loads(saved["content_json"]), report_id, saved["title"]),
        now,
    )
    return report_id


def queue_discovery_notices(runtime, uid, run_id, now=None):
    """Only significant consequences notify; recurring evidence stays in the journal."""
    now = now or utcnow()
    events = rows(
        runtime.storage,
        "SELECT e.finding_id,e.change,e.payload_json,f.revision FROM intelligence_finding_events e JOIN intelligence_findings f ON f.id=e.finding_id AND f.user_id=e.user_id WHERE e.run_id=? AND e.user_id=?",
        (run_id, uid),
    )
    candidates = []
    for e in events:
        f = json.loads(e["payload_json"])
        if (
            e["change"] not in {"new", "developing"}
            or not priority(f)
            or f.get("confidence") == "low"
            or not f.get("notification_reason")
            or (priority(f) == 2 and f.get("confidence") != "high")
            or (e["change"] == "developing" and not f.get("material_change"))
        ):
            continue
        candidates.append((priority(f), e, f))
    for rank, e, f in sorted(candidates, key=lambda c: c[0], reverse=True)[:3]:
        prefix = "discovery:" + e["finding_id"] + ":"
        recent = rows(
            runtime.storage,
            "SELECT event_key FROM intelligence_notices WHERE user_id=? AND event_key LIKE ? AND created_at>? LIMIT 20",
            (uid, prefix + "%", (now - timedelta(hours=24)).isoformat()),
        )
        if recent and (
            rank < 2 or any(r["event_key"].endswith(":urgent") for r in recent)
        ):
            continue
        brief = finding_brief(f)
        key = prefix + str(e["revision"]) + ":" + f["significance"]
        queue_notice(
            runtime,
            uid,
            key,
            {
                "title": ("Notifierr · Attention: " if rank == 2 else "Notifierr · ")
                + brief["title"],
                "body": f["notification_reason"],
                "url": "/?discovery=" + e["finding_id"],
                "tag": "notifierr-discovery-" + e["finding_id"],
                "tier": "DISCOVERY",
                "priority": f["significance"],
            },
            now,
        )


async def housekeeping(runtime, now=None):
    now = now or utcnow()
    for user in runtime.storage.list_users():
        if user.get("account_status") != "active":
            continue
        uid = int(user["id"])
        devices = runtime.storage.list_push_subscriptions(uid)
        for sub in devices:
            replaced = any(
                d.get("enabled")
                and d.get("user_agent")
                and d.get("user_agent") == sub.get("user_agent")
                and d.get("device_label") == sub.get("device_label")
                and str(d.get("created_at") or "")
                > str(sub.get("invalidated_at") or "")
                for d in devices
            )
            if sub.get("invalidated_at") and not replaced:
                queue_notice(
                    runtime,
                    uid,
                    f"push-unavailable:{sub['id']}:{sub['invalidated_at']}",
                    {
                        "title": "Notifierr phone notifications need attention",
                        "body": "A push subscription expired. Open the installed app → Settings → Renew this device. Device re-enrollment is required.",
                        "url": "/?intelligence=1",
                        "tag": "notifierr-push-health",
                        "tier": "SYSTEM",
                    },
                    now,
                )
        state = health(runtime.storage, uid, now)
        if state["host"]["state"] == "overdue":
            queue_notice(
                runtime,
                uid,
                "research-host-overdue:" + state["host"]["last_contact_at"],
                {
                    "title": "Notifierr research host needs attention",
                    "body": "No host heartbeat for 45 minutes. The PC may be asleep, offline or its task stopped. Hosted scanning continues; research may become overdue.",
                    "url": "/?intelligence=1",
                    "tag": "notifierr-research-host",
                    "tier": "SYSTEM",
                },
                now,
            )
        if state["state"] in {"stale", "degraded"}:
            queue_notice(
                runtime,
                uid,
                "ai-health:"
                + state["state"]
                + ":"
                + str(
                    (state.get("latest_run") or {}).get("id")
                    or now.astimezone(EASTERN).date().isoformat()
                ),
                {
                    "title": "Notifierr intelligence needs attention",
                    "body": "AI research is stale or failed. Daily reports will disclose incomplete analysis. Open Intelligence for execution status.",
                    "url": "/?intelligence=1",
                    "tag": "notifierr-ai-health",
                    "tier": "SYSTEM",
                },
                now,
            )
        latest = runtime.storage.latest_successful_scan_cycle_for_modes(
            ["shared_background", "local_background"]
        )
        if latest and (now - parse(latest["finished_at"])).total_seconds() > 1260:
            queue_notice(
                runtime,
                uid,
                "scanner-health:" + now.astimezone(EASTERN).date().isoformat(),
                {
                    "title": "Notifierr scans are overdue",
                    "body": "No successful background scan in more than two normal intervals. Listing data may be stale.",
                    "url": "/?intelligence=1",
                    "tag": "notifierr-scanner-health",
                    "tier": "SYSTEM",
                },
                now,
            )
        queue_daily_report(runtime, user, now)
        record_operational_checkpoints(runtime, uid, now)
    await dispatch_notices(runtime, now)
