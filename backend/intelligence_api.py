"""User-scoped intelligence API; agent credentials cannot access scoring/settings routes."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from datetime import datetime, timedelta
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from . import intelligence as service

router = APIRouter(prefix="/intelligence", tags=["intelligence"])
bearer = HTTPBearer(auto_error=False)


def runtime():
    from . import main

    return main


def owner(credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer)):
    return runtime()._get_current_user(credentials, require_token=True)


def researcher(
    token: Optional[str] = Header(default=None, alias="X-Notifierr-Intelligence-Token"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
):
    r = runtime()
    if token:
        records = service.rows(
            r.storage,
            "SELECT user_id FROM intelligence_credentials WHERE token_hash=?",
            (hashlib.sha256(token.encode()).hexdigest(),),
        )
        user = r.storage.get_user(records[0]["user_id"]) if records else None
        if not user or user.get("account_status") != "active":
            raise HTTPException(401, "Intelligence credential is invalid or revoked")
        return user
    return r._get_current_user(credentials, require_token=True)


class HistoricalReport(BaseModel):
    name: str = Field(pattern=r"^[A-Za-z0-9_.-]+\.md$", max_length=160)
    content: str = Field(max_length=20000)


class RunRequest(BaseModel):
    request_key: str = Field(min_length=1, max_length=150)
    model: str = Field(min_length=1, max_length=100)
    study_end: Optional[datetime] = None
    historical_context: list[HistoricalReport] = Field(
        default_factory=list, max_length=4
    )


class Finding(BaseModel):
    finding_key: str = Field(pattern=r"^[a-z0-9][a-z0-9_.:-]{2,119}$")
    title: str = Field(min_length=8, max_length=250)
    kind: Literal[
        "missed_opportunity",
        "false_positive",
        "terminology",
        "pricing",
        "search",
        "system",
        "pattern",
        "data_quality",
    ]
    status: Literal["open", "resolved"] = "open"
    confidence: Literal["low", "medium", "high"]
    listing_ids: list[str] = Field(max_length=50)
    evidence: str = Field(min_length=30, max_length=6000)
    recommendation: str = Field(min_length=15, max_length=3000)
    regression_test: str = Field(min_length=15, max_length=3000)
    prior_report: Optional[str] = Field(default=None, max_length=160)
    human_title: Optional[str] = Field(default=None, min_length=6, max_length=80)
    practical_impact: Optional[str] = Field(default=None, max_length=180)
    recommended_action: Optional[str] = Field(default=None, max_length=160)
    counterexamples: list[str] = Field(default_factory=list, max_length=5)
    significance: Literal["routine", "notable", "urgent"] = "routine"
    material_change: bool = False
    notification_reason: Optional[str] = Field(default=None, max_length=180)


class Briefing(BaseModel):
    headline: str = Field(min_length=8, max_length=90)
    summary: str = Field(min_length=40, max_length=400)
    market_observation: str = Field(max_length=180)
    attention: list[Annotated[str, Field(max_length=140)]] = Field(
        default_factory=list, max_length=2
    )
    uncertainty: str = Field(max_length=180)
    notification: str = Field(min_length=20, max_length=180)


class ReviewResult(BaseModel):
    analysis_status: Literal["completed", "failed"]
    input_digest: str = Field(min_length=64, max_length=64)
    analyzed_record_count: int = Field(ge=0, le=600)
    daily_conclusion: str = Field(min_length=80, max_length=10000)
    findings: list[Finding] = Field(max_length=50)
    limitations: list[str] = Field(max_length=50)
    proposed_improvements: list[str] = Field(max_length=50)
    alert_investigation: str = Field(min_length=40, max_length=10000)
    search_assessment: str = Field(min_length=40, max_length=10000)
    briefing: Optional[Briefing] = None


class FinishRequest(BaseModel):
    lease_token: str = Field(min_length=20, max_length=100)
    result: Optional[ReviewResult] = None
    error: Optional[str] = Field(default=None, max_length=500)


class HeartbeatRequest(BaseModel):
    lease_token: str = Field(min_length=20, max_length=100)


class HostContact(BaseModel):
    host_id: str = Field(pattern=r"^windows:[a-f0-9]{16,64}$")


@router.post("/host-heartbeat")
def host_heartbeat(request: HostContact, user=Depends(researcher)):
    r, now = runtime(), service.utcnow()
    accepted = r.storage.acquire_worker_lease(
        f"intelligence-host:{int(user['id'])}",
        request.host_id,
        hostname="authenticated-windows-host",
        process_id=0,
        now=now.isoformat(),
        expires_at=(now + timedelta(seconds=service.HOST_CONTACT_SECONDS)).isoformat(),
    )
    if not accepted:
        raise HTTPException(409, "Another host currently owns this heartbeat")
    return service.host_health(r.storage, user["id"], now)


class FindingValidation(BaseModel):
    outcome: Literal["confirmed", "qualified", "not_reproduced", "unresolved"]
    evidence: str = Field(min_length=40, max_length=6000)
    recommendation: str = Field(min_length=15, max_length=3000)
    regression_test: str = Field(min_length=15, max_length=3000)
    listing_ids: list[str] = Field(max_length=50)
    code_references: list[str] = Field(max_length=30)
    replay_digest: str = Field(pattern=r"^[a-f0-9]{64}$")


@router.post("/findings/{finding_id}/validation")
def validate_finding(finding_id: str, request: FindingValidation, user=Depends(owner)):
    r, uid = runtime(), int(user["id"])
    found = service.rows(
        r.storage,
        "SELECT * FROM intelligence_findings WHERE id=? AND user_id=?",
        (finding_id, uid),
    )
    if not found:
        raise HTTPException(404, "Discovery unavailable")
    lineage = service.rows(
        r.storage,
        "SELECT run_id FROM intelligence_finding_events WHERE finding_id=? AND user_id=? ORDER BY created_at DESC LIMIT 1",
        (finding_id, uid),
    )
    if not lineage:
        raise HTTPException(409, "Finding has no research lineage")
    validation = {
        **request.model_dump(),
        "actor": "owner-authorized interactive Codex validation",
        "production_scoring_changed": False,
    }
    event_id = service.evidence_hash(
        {"user": uid, "finding": finding_id, "validation": validation}
    )[:32]
    finding = json.loads(found[0]["payload_json"])
    payload = {
        **finding,
        "evidence": request.evidence,
        "recommendation": request.recommendation,
        "regression_test": request.regression_test,
        "listing_ids": request.listing_ids,
        "research_validation": validation,
    }
    inserted = service.write(
        r.storage,
        "INSERT INTO intelligence_finding_events (id,user_id,finding_id,run_id,change,payload_json,created_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING",
        (
            event_id,
            uid,
            finding_id,
            lineage[0]["run_id"],
            "validation_" + request.outcome,
            service.dump(payload),
            service.utcnow().isoformat(),
        ),
    )
    return {
        "id": event_id,
        "recorded": bool(inserted),
        "outcome": request.outcome,
        "production_scoring_changed": False,
    }


@router.get("/replay-export")
def replay_export(
    extra_ids: list[str] = Query(default=[], max_length=30), user=Depends(researcher)
):
    """Freeze actual stored input/context. Candidate evaluation stays offline."""
    from .profitability import planning_settings
    from .research_candidates import SCORING_ENVIRONMENT_KEYS
    from .research_replay import frozen_case, source_fingerprints

    r, uid, now = runtime(), int(user["id"]), service.utcnow()
    journal = service.finding_rows(r.storage, uid, 200)
    lineage = service.rows(
        r.storage,
        "SELECT finding_id,payload_json FROM intelligence_finding_events WHERE user_id=? ORDER BY created_at DESC LIMIT 1500",
        (uid,),
    )
    keys = {f["id"]: f["finding_key"] for f in journal}
    ids = {}
    for event in lineage:
        for ident in json.loads(event["payload_json"]).get("listing_ids", []):
            ids.setdefault(ident, set()).add(
                keys.get(event["finding_id"], "historical")
            )
    for ident in extra_ids:
        ids.setdefault(ident, set()).add("counterexample_control")
    resolved = r._resolve_effective_user_settings(user)
    context = r._build_user_pricing_context(uid)
    captured = []
    unavailable = []
    for ident in sorted(ids)[:150]:
        try:
            item = r._item_detail_payload(user, ident)["item"]
        except HTTPException as exc:
            if exc.status_code != 404:
                raise
            unavailable.append(ident)
            continue
        traces = [
            t
            for t in r.storage.list_decision_traces_for_item(ident, limit=100)
            if int(t.get("user_id") or 0) == uid
        ][:10]
        captured.append(
            frozen_case(
                item,
                finding_keys=sorted(ids[ident]),
                traces=traces,
                captured_at=now.isoformat(),
                uncertainties=[
                    "Current stored input may differ from historical trace inputs; historical exact-input replay is not claimed"
                ],
            )
        )
    safe_notification = {
        k: resolved.notification_settings.get(k)
        for k in (
            "gem_min_expected_profit",
            "profitable_min_expected_profit",
            "review_min_expected_profit",
            "review_min_upside_profit",
            "gem_min_roi",
            "profitable_min_roi",
            "review_min_roi",
            "max_listing_age_minutes",
        )
    }
    return {
        "schema": 1,
        "captured_at": now.isoformat(),
        "implementation_at_capture": source_fingerprints(),
        "context": {
            "repair": context.repair_values,
            "resale": context.resale_research,
            "rules": r.scoring_rules,
            "planning": planning_settings(),
            "scoring_environment": {k: os.getenv(k) for k in SCORING_ENVIRONMENT_KEYS},
            "settings": {
                "min_score_to_alert": resolved.min_score_to_alert,
                "min_profit_to_alert": resolved.min_profit_to_alert,
                "risky_score_min": resolved.risky_score_range[0],
                "risky_score_max": resolved.risky_score_range[1],
                "max_alert_item_age_minutes": resolved.max_alert_item_age_minutes,
            },
            "notification_settings": safe_notification,
        },
        "cases": captured,
        "coverage": {
            "referenced_ids": len(ids),
            "export_limit": 150,
            "deferred_ids": max(0, len(ids) - 150),
            "unavailable_ids": unavailable,
            "trace_limit_per_listing": 10,
        },
        "operational_evidence": {
            "current": service.current_operational_context(r, user),
            "last_24_hours": service.operational_summary(r.storage, uid, now),
            "search_coverage": service.search_research_context(
                r,
                uid,
                getattr(resolved, "keywords", []),
                (now - timedelta(hours=24)).isoformat(),
                now.isoformat(),
            ),
        },
    }


@router.get("/checkpoints")
def checkpoints(user=Depends(researcher)):
    return service.operational_checkpoints(runtime().storage, user["id"])


class CheckpointBaseline(BaseModel):
    release_ref: str = Field(pattern=r"^[a-f0-9]{7,40}$")
    since: datetime


@router.post("/checkpoints/baseline")
def checkpoint_baseline(request: CheckpointBaseline, user=Depends(owner)):
    now = service.utcnow()
    if (
        request.since.tzinfo is None
        or not now - timedelta(days=3) <= request.since <= now
    ):
        raise HTTPException(
            422,
            "Baseline must be an aware, past timestamp within the retained observation window",
        )
    evidence = {
        "release_ref": request.release_ref,
        "baseline_at": request.since.isoformat(),
        "basis": "Owner-selected conservative release floor; passing still requires actual persisted execution history",
    }
    uid = int(user["id"])
    service.write(
        runtime().storage,
        "INSERT INTO intelligence_notices (id,user_id,event_key,channel,status,payload_json,next_attempt_at,created_at,updated_at) VALUES (?,?,?,'in_app','recorded',?,?,?,?) ON CONFLICT(user_id,event_key,channel) DO NOTHING",
        (
            secrets.token_hex(16),
            uid,
            "checkpoint:baseline:" + request.release_ref,
            service.dump(evidence),
            now.isoformat(),
            now.isoformat(),
            now.isoformat(),
        ),
    )
    return service.operational_checkpoints(runtime().storage, uid, now)


class InvalidateRequest(BaseModel):
    reason: str = Field(min_length=20, max_length=500)


@router.post("/runs/{run_id}/invalidate")
def invalidate(run_id: str, request: InvalidateRequest, user=Depends(owner)):
    try:
        return service.invalidate_unanalyzed_run(
            runtime(), user, run_id, request.reason
        )
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None


@router.post("/credentials")
def create_credential(user=Depends(owner)):
    token = secrets.token_urlsafe(48)
    service.write(
        runtime().storage,
        "INSERT INTO intelligence_credentials (user_id,token_hash,created_at) VALUES (?,?,?) ON CONFLICT(user_id) DO UPDATE SET token_hash=excluded.token_hash,created_at=excluded.created_at",
        (
            user["id"],
            hashlib.sha256(token.encode()).hexdigest(),
            service.utcnow().isoformat(),
        ),
    )
    return {
        "token": token,
        "scope": "intelligence:read,review:submit",
        "note": "Displayed once. Store outside the repository; rotation revokes the previous token.",
    }


@router.delete("/credentials")
def revoke_credential(user=Depends(owner)):
    service.write(
        runtime().storage,
        "DELETE FROM intelligence_credentials WHERE user_id=?",
        (user["id"],),
    )
    return {"revoked": True}


@router.get("/status")
def status(compact: bool = False, user=Depends(researcher)):
    r = runtime()
    notices = (
        []
        if compact
        else service.rows(
            r.storage,
            "SELECT id,event_key,channel,status,error,attempts,created_at,updated_at FROM intelligence_notices WHERE user_id=? ORDER BY created_at DESC LIMIT 50",
            (user["id"],),
        )
    )
    devices = r.storage.list_push_subscriptions(user["id"])
    health = service.health(r.storage, user["id"])
    if compact:
        health.pop("recent_runs", None)
    return {
        **health,
        "notices": notices,
        "push_reenrollment_required": bool(
            any(d.get("invalidated_at") for d in devices)
            and not any(d.get("enabled") for d in devices)
        ),
    }


@router.get("/findings")
def findings(limit: int = Query(default=100, ge=1, le=200), user=Depends(researcher)):
    return {
        "findings": [
            {k: v for k, v in row.items() if k != "payload_json"}
            for row in service.finding_rows(runtime().storage, user["id"], limit)
        ]
    }


@router.get("/findings/{finding_id}/history")
def finding_history(finding_id: str, user=Depends(researcher)):
    records = service.rows(
        runtime().storage,
        "SELECT run_id,change,payload_json,created_at FROM intelligence_finding_events WHERE finding_id=? AND user_id=? ORDER BY created_at",
        (finding_id, user["id"]),
    )
    return {
        "history": [
            {
                "run_id": r["run_id"],
                "change": r["change"],
                "finding": json.loads(r["payload_json"]),
                "created_at": r["created_at"],
            }
            for r in records
        ]
    }


@router.post("/runs")
def start(request: RunRequest, user=Depends(researcher)):
    if request.study_end and (
        request.study_end.tzinfo is None
        or not service.utcnow() - timedelta(days=90)
        <= request.study_end
        <= service.utcnow()
    ):
        raise HTTPException(
            422, "study_end must be an aware timestamp within the previous 90 days"
        )
    return service.start_run(
        runtime(),
        user,
        request.request_key,
        request.model,
        request.study_end,
        [r.model_dump() for r in request.historical_context],
    )


@router.post("/runs/{run_id}/heartbeat")
def heartbeat(run_id: str, request: HeartbeatRequest, user=Depends(researcher)):
    r, now = runtime(), service.utcnow()
    try:
        service.owned_run(r.storage, user["id"], run_id, request.lease_token)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None
    if not r.storage.renew_worker_lease(
        f"intelligence:{user['id']}",
        run_id,
        now=now.isoformat(),
        expires_at=(now + timedelta(seconds=service.LEASE_SECONDS)).isoformat(),
    ):
        raise HTTPException(409, "Intelligence lease lost")
    service.write(
        r.storage,
        "UPDATE intelligence_runs SET heartbeat_at=? WHERE id=? AND user_id=? AND status='running'",
        (now.isoformat(), run_id, user["id"]),
    )
    return {"alive": True}


@router.post("/runs/{run_id}/finish")
async def finish(run_id: str, request: FinishRequest, user=Depends(researcher)):
    if bool(request.result) == bool(request.error):
        raise HTTPException(422, "Provide exactly one result or error")
    r = runtime()
    try:
        payload = request.result.model_dump() if request.result else None
        answer = service.finish_run(
            r, user, run_id, request.lease_token, result=payload, error=request.error
        )
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None
    if not request.error:
        service.queue_discovery_notices(r, user["id"], run_id)
    await service.housekeeping(r)
    return answer


@router.post("/runs/{run_id}/publish")
async def recover_publication(
    run_id: str, result: ReviewResult, user=Depends(researcher)
):
    """Resume a saved result after transport failure; the scoped credential is required."""
    found = service.rows(
        runtime().storage,
        "SELECT * FROM intelligence_runs WHERE id=? AND user_id=?",
        (run_id, user["id"]),
    )
    if not found:
        raise HTTPException(404, "Execution not found")
    run = found[0]
    if run["status"] in {"completed", "no_changes"}:
        previous = json.loads(run["result_json"])
        if ReviewResult.model_validate(previous).model_dump() == result.model_dump():
            service.queue_discovery_notices(runtime(), user["id"], run_id)
            await service.housekeeping(runtime())
            return {"run_id": run_id, "status": "completed", "already_published": True}
        raise HTTPException(409, "Execution already contains a different result")
    return await finish(
        run_id, FinishRequest(lease_token=run["lease_token"], result=result), user
    )


@router.get("/reports")
def reports(user=Depends(researcher)):
    return {
        "reports": [
            r
            for r in service.rows(
                runtime().storage,
                "SELECT id,report_day,title,created_at,updated_at FROM intelligence_reports WHERE user_id=? ORDER BY report_day DESC LIMIT 30",
                (user["id"],),
            )
        ]
    }


@router.get("/reports/{report_id}")
def report_detail(
    report_id: str,
    presentation: Literal["full", "summary"] = "full",
    user=Depends(researcher),
):
    found = service.rows(
        runtime().storage,
        "SELECT id,report_day,title,content_json,created_at,updated_at FROM intelligence_reports WHERE id=? AND user_id=?",
        (report_id, user["id"]),
    )
    if not found:
        raise HTTPException(404, "Report unavailable")
    report = found[0]
    content = content_for_presentation(json.loads(report["content_json"]))
    if presentation == "summary":
        from .dashboard_views import card

        content = {
            "briefing": content["briefing"],
            "operations": {
                k: (content.get("operations") or {}).get(k)
                for k in ("background_cycles", "new_listings", "alerts_sent")
            },
            "notification_status": {
                "active_push_devices": (content.get("notification_status") or {}).get(
                    "active_push_devices"
                )
            },
            "opportunities": [
                card(item) for item in content.get("opportunities", [])[:3]
            ],
            "daily_discoveries": [
                {
                    k: finding.get(k)
                    for k in (
                        "id",
                        "finding_key",
                        "human_title",
                        "title",
                        "practical_impact",
                        "recommended_action",
                        "brief",
                    )
                }
                for finding in content.get("daily_discoveries", [])[:3]
            ],
            "incomplete": content.get("incomplete", False),
        }
    return {
        **{k: v for k, v in report.items() if k != "content_json"},
        "content": content,
    }


@router.post("/reports/generate")
async def generate(notify: bool = False, user=Depends(owner)):
    r = runtime()
    report_id = service.generate_report(r, user, refresh=True, force=True)
    if notify and report_id:
        report = service.rows(
            r.storage,
            "SELECT content_json,title FROM intelligence_reports WHERE id=? AND user_id=?",
            (report_id, user["id"]),
        )[0]
        content = json.loads(report["content_json"])
        latest = service.rows(
            r.storage,
            "SELECT id FROM intelligence_runs WHERE user_id=? AND status='completed' ORDER BY finished_at DESC LIMIT 1",
            (user["id"],),
        )
        service.queue_notice(
            r,
            user["id"],
            "report-verification:"
            + report_id
            + ":"
            + (latest[0]["id"] if latest else "incomplete"),
            service.report_notice(content, report_id, report["title"]),
        )
    await service.dispatch_notices(r)
    return {"report_id": report_id}


def content_for_presentation(content):
    return {**content, "briefing": service.briefing_for(content)}


@router.get("/developments")
def developments(user=Depends(researcher)):
    return {
        "developments": service.rows(
            runtime().storage,
            "SELECT e.id,e.finding_id,e.run_id,e.change,e.created_at,f.title FROM intelligence_finding_events e JOIN intelligence_findings f ON f.id=e.finding_id AND f.user_id=e.user_id WHERE e.user_id=? ORDER BY e.created_at DESC LIMIT 100",
            (user["id"],),
        )
    }


@router.get("/runs/{run_id}")
def research_detail(run_id: str, user=Depends(researcher)):
    found = service.rows(
        runtime().storage,
        "SELECT * FROM intelligence_runs WHERE id=? AND user_id=?",
        (run_id, user["id"]),
    )
    if not found:
        raise HTTPException(404, "Research unavailable")
    run = found[0]
    return {
        "run": service.public_run(run),
        "result": json.loads(run["result_json"]),
        "evidence": json.loads(run["evidence_json"]),
    }


@router.get("/findings/{finding_id}")
def finding_detail(finding_id: str, user=Depends(researcher)):
    found = service.rows(
        runtime().storage,
        "SELECT * FROM intelligence_findings WHERE id=? AND user_id=?",
        (finding_id, user["id"]),
    )
    if not found:
        raise HTTPException(404, "Discovery unavailable")
    row = found[0]
    return {
        **{k: v for k, v in row.items() if k != "payload_json"},
        "finding": json.loads(row["payload_json"]),
    }
