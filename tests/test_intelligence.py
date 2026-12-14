from __future__ import annotations

import asyncio
import gzip
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend import intelligence as intel
from backend import main
from backend.auth import hash_password
from backend.config import Settings
from backend.polling import observe_cron_execution
from backend.research_identity import bundle_hash, evidence_hash
from backend.storage import Storage


@pytest.fixture
def runtime(monkeypatch, tmp_path):
    storage = Storage(tmp_path / "intelligence.sqlite3")
    user = storage.create_user(
        email="analyst@example.test",
        password_hash=hash_password("test-password"),
        role="admin",
        baseline_keywords=[],
    )
    monkeypatch.setattr(main, "storage", storage)
    monkeypatch.setattr(
        main,
        "settings",
        Settings(
            auth_required=True,
            auth_secret_key="test-secret-that-is-long-enough-for-signing",
        ),
    )
    main._polling_status_cache.clear()
    return main, user


def snapshot():
    return {
        "records": [
            {
                "record_key": "current:item-1",
                "item_id": "item-1",
                "content_hash": "h1",
                "evidence": {"title": "Phone with cracked screen"},
            }
        ],
        "decision_traces_last_24h": [],
        "previous_findings": [],
        "coverage": {"selected_records": 1},
    }


def result():
    return {
        "analysis_status": "completed",
        "input_digest": intel.review_digest(snapshot()),
        "analyzed_record_count": 1,
        "daily_conclusion": "The cracked-screen handset merits a targeted review of missing screen-cost evidence; positive estimates alone do not establish a missed purchase.",
        "findings": [
            {
                "finding_key": "screen-price-gap",
                "title": "Missing screen-price evidence",
                "kind": "pricing",
                "status": "open",
                "confidence": "medium",
                "listing_ids": ["item-1"],
                "evidence": "The listing names a cracked screen but its specific parts cost remains unavailable.",
                "recommendation": "Validate a model-specific screen cost before changing eligibility.",
                "regression_test": "Replay the missing-cost handset and a known accessory negative control.",
            }
        ],
        "limitations": ["No realized purchase or resale outcomes."],
        "proposed_improvements": ["Validate screen-price coverage."],
        "alert_investigation": "This example is insufficient-data, not proof of a qualifying undelivered alert.",
        "search_assessment": "This sample cannot establish population-wide search coverage or yield.",
    }


def test_semantic_bundle_hash_ignores_generation_compression_and_retention_times():
    def bundle(generated, price=10):
        rows = [
            {"type": "summary", "schema": 1, "generated_at": generated},
            {
                "type": "evidence",
                "item_id": "a",
                "updated_at": generated,
                "evidence": {"price": price, "archived_at": generated},
            },
        ]
        return gzip.compress("\n".join(json.dumps(r) for r in rows).encode())

    assert bundle_hash(bundle("old")) == bundle_hash(bundle("new"))
    assert bundle_hash(bundle("old")) != bundle_hash(bundle("new", price=11))
    assert evidence_hash({"feedback": "good"}) != evidence_hash({"feedback": "bad"})


def test_run_lease_completion_cursor_and_finding_history(runtime, monkeypatch):
    r, user = runtime
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: snapshot())
    first = intel.start_run(r, user, "first", "supported-model")
    assert intel.start_run(r, user, "competing", "supported-model")["busy"]
    with pytest.raises(ValueError, match="no longer owned"):
        intel.finish_run(r, user, first["run_id"], "wrong-token", result=result())
    intel.finish_run(r, user, first["run_id"], first["lease_token"], result=result())
    assert len(intel.rows(r.storage, "SELECT * FROM intelligence_evidence")) == 1
    assert intel.finding_rows(r.storage, user["id"])[0]["revision"] == 1
    assert intel.start_run(r, user, "first", "supported-model")["already_exists"]
    second = intel.start_run(r, user, "second", "supported-model")
    intel.finish_run(r, user, second["run_id"], second["lease_token"], result=result())
    assert len(intel.rows(r.storage, "SELECT * FROM intelligence_finding_events")) == 1
    changed = snapshot()
    changed["records"][0]["content_hash"] = "h2"
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: changed)
    third = intel.start_run(r, user, "third", "supported-model")
    changed_result = result()
    changed_result["input_digest"] = intel.review_digest(changed)
    intel.finish_run(
        r, user, third["run_id"], third["lease_token"], result=changed_result
    )
    finding = intel.finding_rows(r.storage, user["id"])[0]
    assert finding["status"] == "developing" and finding["revision"] == 2


def test_failed_review_keeps_evidence_pending_and_next_execution_runs(
    runtime, monkeypatch
):
    r, user = runtime
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: snapshot())
    run = intel.start_run(r, user, "failure", "supported-model")
    intel.finish_run(r, user, run["run_id"], run["lease_token"], error="ProviderError")
    assert intel.rows(r.storage, "SELECT * FROM intelligence_evidence") == []
    assert "run_id" in intel.start_run(r, user, "recovery", "supported-model")


def test_unrecognized_listing_does_not_commit_review_or_cursor(runtime, monkeypatch):
    r, user = runtime
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: snapshot())
    run = intel.start_run(r, user, "unknown-listing", "supported-model")
    bad = result()
    bad["findings"][0]["listing_ids"] = ["invented"]
    with pytest.raises(ValueError, match="outside"):
        intel.finish_run(r, user, run["run_id"], run["lease_token"], result=bad)
    assert intel.rows(r.storage, "SELECT * FROM intelligence_findings") == []
    assert intel.rows(r.storage, "SELECT * FROM intelligence_evidence") == []


@pytest.mark.parametrize(
    "before,after",
    [
        ("2026-03-09T11:59:00+00:00", "2026-03-09T12:00:00+00:00"),
        ("2026-11-02T12:59:00+00:00", "2026-11-02T13:00:00+00:00"),
    ],
)
def test_daily_eastern_schedule_and_zero_opportunity_notice(
    runtime, monkeypatch, before, after
):
    r, user = runtime
    monkeypatch.setattr(r, "_decorate_dashboard_items", lambda *_: [])
    assert intel.generate_report(r, user, now=datetime.fromisoformat(before)) is None
    assert intel.queue_daily_report(r, user, datetime.fromisoformat(before)) is None
    report_id = intel.queue_daily_report(r, user, datetime.fromisoformat(after))
    assert intel.queue_daily_report(r, user, datetime.fromisoformat(after)) is None
    assert report_id == intel.generate_report(
        r, user, now=datetime.fromisoformat(after)
    )
    stored = intel.rows(r.storage, "SELECT * FROM intelligence_reports")
    assert len(stored) == 1
    assert json.loads(stored[0]["content_json"])["incomplete"]
    notices = intel.rows(r.storage, "SELECT * FROM intelligence_notices")
    assert len(notices) == 1 and notices[0]["channel"] == "in_app"


def test_scheduled_job_health_uses_background_history_and_becomes_stale():
    now = datetime(2026, 12, 11, 20, tzinfo=timezone.utc)
    cycle = {
        "started_at": (now - timedelta(minutes=5)).isoformat(),
        "finished_at": (now - timedelta(minutes=4)).isoformat(),
        "background_poll_seconds": 600,
        "status": "completed",
        "worker_id": "remote-cron",
    }
    payload = {"effective_interval_seconds": 600, "state": "disabled", "enabled": False}
    current = observe_cron_execution(payload, cycle, cycle, user_enabled=True, now=now)
    assert current["state"] == "running" and current["enabled"]
    assert current["last_success_overdue_after_seconds"] == 1260
    assert (
        observe_cron_execution(
            payload, cycle, cycle, user_enabled=True, now=now + timedelta(hours=1)
        )["state"]
        == "stopped"
    )
    assert (
        observe_cron_execution(payload, cycle, cycle, user_enabled=False, now=now)[
            "state"
        ]
        == "disabled"
    )


def test_scoped_credentials_cannot_change_settings_or_read_another_user(runtime):
    r, user = runtime
    client = TestClient(r.app)
    login = client.post(
        "/auth/login", json={"email": user["email"], "password": "test-password"}
    )
    owner_headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    token = client.post("/intelligence/credentials", headers=owner_headers).json()[
        "token"
    ]
    headers = {"X-Notifierr-Intelligence-Token": token}
    assert client.get("/intelligence/status", headers=headers).status_code == 200
    assert client.get("/settings", headers=headers).status_code == 401
    assert client.get("/intelligence/findings").status_code == 401
    other = r.storage.create_user(
        email="other@example.test", password_hash="unused", baseline_keywords=[]
    )
    intel.write(
        r.storage,
        "INSERT INTO intelligence_reports (id,user_id,report_day,title,content_json,created_at,updated_at) VALUES (?,?,?,?,?,?,?)",
        ("private", other["id"], "2026-12-11", "private", "{}", "now", "now"),
    )
    assert client.get("/intelligence/reports", headers=headers).json()["reports"] == []
    client.delete("/intelligence/credentials", headers=owner_headers)
    assert client.get("/intelligence/status", headers=headers).status_code == 401


def test_outbox_claims_are_durable_and_channels_retry_independently(
    runtime, monkeypatch
):
    r, user = runtime
    now = datetime(2026, 12, 11, 20, tzinfo=timezone.utc)
    for channel in ("push:1", "push:2"):
        intel.write(
            r.storage,
            "INSERT INTO intelligence_notices (id,user_id,event_key,channel,status,payload_json,next_attempt_at,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (
                channel,
                user["id"],
                "daily:test",
                channel,
                "pending",
                json.dumps({"title": "Daily", "body": "Report", "tier": "DAILY"}),
                now.isoformat(),
                now.isoformat(),
                now.isoformat(),
            ),
        )
    calls = []

    def send(*args, **kwargs):
        device = kwargs["subscription_ids"][0]
        calls.append(device)
        return SimpleNamespace(sent=device == 1, disabled=0, selected=1)

    monkeypatch.setattr("backend.push.send_push_to_user", send)

    async def concurrent():
        await asyncio.gather(
            intel.dispatch_notices(r, now), intel.dispatch_notices(r, now)
        )

    asyncio.run(concurrent())
    assert sorted(calls) == [1, 2]
    statuses = {
        n["channel"]: n["status"]
        for n in intel.rows(r.storage, "SELECT * FROM intelligence_notices")
    }
    assert statuses == {"push:1": "accepted", "push:2": "retry"}
    asyncio.run(intel.dispatch_notices(r, now + timedelta(hours=1)))
    assert calls.count(1) == 1 and calls.count(2) == 2


def test_deal_discord_success_keeps_failed_phone_retry(runtime, monkeypatch):
    from dataclasses import replace
    from backend.alerting import AlertDecision
    from backend.push import PushResult

    r, user = runtime
    monkeypatch.setattr(
        r,
        "settings",
        replace(
            r.settings,
            vapid_public_key="public",
            vapid_private_key_b64="private",
            vapid_subject="mailto:test@example.test",
        ),
    )
    device = r.storage.upsert_push_subscription(
        user_id=user["id"],
        endpoint_hash="device",
        endpoint="unused",
        p256dh="unused",
        auth="unused",
    )
    calls = []

    class Notifier:
        webhook_url = "https://discord.example.test/never-live"
        last_provider_status = 204

        async def send_deal(self, item):
            calls.append("discord")
            return True

    def failed_push(storage, settings, **kwargs):
        storage.record_push_delivery(
            user_id=user["id"],
            subscription_id=device["id"],
            item_id="item-1",
            notification_tier="PROFITABLE",
            status="failed",
            provider_status=503,
            error_category="provider_rejected",
        )
        return PushResult(selected=1, failed=1)

    monkeypatch.setattr(r, "send_push_to_user", failed_push)
    item = {
        "item_id": "item-1",
        "title": "iPhone cracked screen",
        "model": "iPhone 14",
        "total_cost": 100,
        "profit_mid": 80,
        "availability_status": "active",
    }
    assert asyncio.run(
        r._send_alert_notification(
            Notifier(),
            item,
            user_id=user["id"],
            scan_cycle_id=None,
            destination_source="per_user",
            decision=AlertDecision(True, "PROFITABLE"),
        )
    )
    attempts = intel.rows(r.storage, "SELECT channel,status FROM intelligence_notices")
    assert {a["channel"]: a["status"] for a in attempts} == {
        "discord": "accepted",
        f"push:{device['id']}": "retry",
    }
    monkeypatch.setattr(
        "backend.push.send_push_to_user",
        lambda *args, **kwargs: PushResult(selected=1, accepted=1),
    )
    asyncio.run(intel.dispatch_notices(r, intel.utcnow() + timedelta(minutes=3)))
    assert all(
        a["status"] == "accepted"
        for a in intel.rows(r.storage, "SELECT status FROM intelligence_notices")
    )
    assert calls == ["discord"]


def test_snapshot_failure_is_persisted_and_releases_lease(runtime, monkeypatch):
    r, user = runtime

    def fail(*args):
        raise RuntimeError("fake data failure")

    monkeypatch.setattr(intel, "build_snapshot", fail)
    with pytest.raises(RuntimeError):
        intel.start_run(r, user, "snapshot-failed", "supported-model")
    stored = intel.rows(
        r.storage, "SELECT status,error,result_json FROM intelligence_runs"
    )[0]
    assert stored["status"] == "failed" and stored["error"] == "RuntimeError"
    assert json.loads(stored["result_json"]) == {}
    assert r.storage.get_worker_lease(f"intelligence:{user['id']}") is None


def test_prior_markdown_conclusion_is_imported_as_previously_reported(
    runtime, monkeypatch
):
    r, user = runtime
    evidence = snapshot()
    evidence["records"][0]["item_id"] = "v1|123|0"
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: evidence)
    context = [
        {
            "name": "2026-12-04.md",
            "content": "A previous review identified v1|123|0 with missing screen-price evidence.",
        }
    ]
    run = intel.start_run(
        r, user, "legacy-history", "supported-model", historical_context=context
    )
    analysis = result()
    analysis["input_digest"] = intel.review_digest(evidence)
    analysis["findings"][0].update(
        listing_ids=["v1|123|0"], prior_report="2026-12-04.md"
    )
    intel.finish_run(r, user, run["run_id"], run["lease_token"], result=analysis)
    finding = intel.finding_rows(r.storage, user["id"])[0]
    assert finding["status"] == "previously_reported"
    compact = json.loads(
        intel.rows(r.storage, "SELECT evidence_json FROM intelligence_runs")[0][
            "evidence_json"
        ]
    )
    assert compact["historical_context"] == context


def test_report_detail_is_user_scoped_and_list_is_compact(runtime):
    r, user = runtime
    other = r.storage.create_user(
        email="private-report@example.test",
        password_hash="unused",
        baseline_keywords=[],
    )
    for uid, key in [(user["id"], "mine"), (other["id"], "other")]:
        intel.write(
            r.storage,
            "INSERT INTO intelligence_reports (id,user_id,report_day,title,content_json,created_at,updated_at) VALUES (?,?,?,?,?,?,?)",
            (
                key,
                uid,
                "2026-12-11",
                "Report",
                json.dumps({"conclusion": "private"}),
                "now",
                "now",
            ),
        )
    client = TestClient(r.app)
    token = client.post(
        "/auth/login", json={"email": user["email"], "password": "test-password"}
    ).json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    listing = client.get("/intelligence/reports", headers=headers).json()["reports"]
    assert (
        len(listing) == 1
        and "content_json" not in listing[0]
        and "content" not in listing[0]
    )
    assert (
        client.get("/intelligence/reports/mine", headers=headers).json()["content"][
            "conclusion"
        ]
        == "private"
    )
    assert client.get("/intelligence/reports/other", headers=headers).status_code == 404


def test_summary_projection_keeps_legacy_briefing_and_finances_without_technical_payload(
    runtime,
):
    r, user = runtime
    content = {
        "conclusion": "A restricted phone needs verification before using the projected margin. "
        * 100,
        "alert_investigation": "full technical evidence " * 1000,
        "operations": {"background_cycles": 144, "new_listings": 15, "alerts_sent": 0},
        "opportunities": [
            {
                "item_id": "listing",
                "profit_mid": 0,
                "profit_low": -10,
                "estimated_profit_available": True,
                "raw_description": "large raw data",
            }
        ],
        "daily_discoveries": [],
    }
    intel.write(
        r.storage,
        "INSERT INTO intelligence_reports (id,user_id,report_day,title,content_json,created_at,updated_at) VALUES (?,?,?,?,?,?,?)",
        (
            "projection",
            user["id"],
            "2026-12-13",
            "Report",
            json.dumps(content),
            "now",
            "now",
        ),
    )
    client = TestClient(r.app)
    token = client.post(
        "/auth/login", json={"email": user["email"], "password": "test-password"}
    ).json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    full = client.get("/intelligence/reports/projection", headers=headers)
    brief = client.get(
        "/intelligence/reports/projection?presentation=summary", headers=headers
    )
    assert brief.status_code == 200
    answer = brief.json()["content"]
    assert answer["briefing"]["legacy_excerpt"]
    assert answer["operations"]["background_cycles"] == 144
    assert answer["opportunities"][0]["profit_mid"] == 0
    assert answer["opportunities"][0]["profit_low"] == -10
    assert "raw_description" not in answer["opportunities"][0]
    assert "alert_investigation" not in answer
    assert len(brief.content) < len(full.content) / 5
    assert (
        full.json()["content"]["alert_investigation"] == content["alert_investigation"]
    )


def test_compact_health_does_not_load_completed_research_bodies(runtime, monkeypatch):
    r, user = runtime
    statements = []
    original_rows = intel.rows

    def record(storage, sql, params=()):
        statements.append(sql)
        return original_rows(storage, sql, params)

    monkeypatch.setattr(intel, "rows", record)
    client = TestClient(r.app)
    token = client.post(
        "/auth/login", json={"email": user["email"], "password": "test-password"}
    ).json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    full = client.get("/intelligence/status", headers=headers).json()
    compact = client.get("/intelligence/status?compact=true", headers=headers).json()
    assert compact["state"] == full["state"]
    assert compact["host"] == full["host"]
    assert "recent_runs" in full and "recent_runs" not in compact
    assert compact["notices"] == []
    health_queries = [sql for sql in statements if "FROM intelligence_runs" in sql]
    assert health_queries and all(
        "SELECT *" not in sql
        and "result_json" not in sql
        and "evidence_json" not in sql
        for sql in health_queries
    )


def test_declined_analysis_cannot_advance_cursor_or_claim_health(runtime, monkeypatch):
    r, user = runtime
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: snapshot())
    run = intel.start_run(r, user, "declined-analysis", "supported-model")
    declined = result()
    declined.update(
        analysis_status="failed",
        analyzed_record_count=0,
        findings=[],
        daily_conclusion="The review could not be completed because the environment blocked reading the supplied evidence. No conclusions are supported.",
    )
    answer = intel.finish_run(
        r, user, run["run_id"], run["lease_token"], result=declined
    )
    assert answer["status"] == "failed"
    assert not intel.rows(r.storage, "SELECT * FROM intelligence_evidence")
    assert intel.health(r.storage, user["id"])["last_success_at"] is None


def test_wrong_evidence_acknowledgement_is_rejected(runtime, monkeypatch):
    r, user = runtime
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: snapshot())
    run = intel.start_run(r, user, "wrong-digest", "supported-model")
    bad = result()
    bad["input_digest"] = "0" * 64
    with pytest.raises(ValueError, match="acknowledgement"):
        intel.finish_run(r, user, run["run_id"], run["lease_token"], result=bad)
    assert not intel.rows(r.storage, "SELECT * FROM intelligence_evidence")


def test_owner_can_invalidate_false_completion_without_removing_history(
    runtime, monkeypatch
):
    r, user = runtime
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: snapshot())
    run = intel.start_run(r, user, "false-completion", "supported-model")
    empty = result()
    empty["findings"] = []
    intel.finish_run(r, user, run["run_id"], run["lease_token"], result=empty)
    correction = intel.invalidate_unanalyzed_run(
        r, user, run["run_id"], "Execution blocked before any input was read"
    )
    assert correction["evidence_requeued"] == 1
    assert intel.health(r.storage, user["id"])["last_success_at"] is None
    row = intel.rows(r.storage, "SELECT * FROM intelligence_evidence")[0]
    assert row["content_hash"] == "invalidated-unreviewed"
    assert row["observed_at"].startswith("1970")
    assert intel.rows(r.storage, "SELECT * FROM intelligence_runs")[0]["result_json"]


def test_inline_evidence_uses_parent_calculations_and_keeps_all_selected_records():
    from backend.scripts.intelligence_review import inline_evidence

    supplied = snapshot()
    supplied["records"][0]["evidence"]["raw_description"] = "x" * 3000
    context = inline_evidence(supplied)
    assert len(context["records"]) == 1
    assert context["python_summary"]["record_count"] == 1
    assert context["python_summary"]["input_digest"] == intel.review_digest(supplied)
    assert "EXCERPT" in context["records"][0]["evidence"]["raw_description"]


def test_saved_result_publication_is_scoped_and_idempotent(runtime, monkeypatch):
    r, user = runtime
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: snapshot())

    async def quiet(*args, **kwargs):
        return None

    monkeypatch.setattr(intel, "housekeeping", quiet)
    run = intel.start_run(r, user, "publication-recovery", "supported-model")
    client = TestClient(r.app)
    token = client.post(
        "/auth/login", json={"email": user["email"], "password": "test-password"}
    ).json()["access_token"]
    owner_headers = {"Authorization": "Bearer " + token}
    scoped = client.post("/intelligence/credentials", headers=owner_headers).json()[
        "token"
    ]
    headers = {"X-Notifierr-Intelligence-Token": scoped}
    path = "/intelligence/runs/" + run["run_id"] + "/publish"
    assert client.post(path, json=result()).status_code == 401
    assert (
        client.post(path, headers=headers, json=result()).json()["status"]
        == "completed"
    )
    assert client.post(path, headers=headers, json=result()).json()["already_published"]
    assert len(intel.rows(r.storage, "SELECT * FROM intelligence_finding_events")) == 1
    changed = result()
    changed["daily_conclusion"] += " Different result."
    assert client.post(path, headers=headers, json=changed).status_code == 409


def test_publication_retries_temporary_outage_without_reexecuting_ai(monkeypatch):
    import httpx
    from backend.scripts import intelligence_review as runner

    attempts = []

    def transport(request):
        attempts.append(request)
        return httpx.Response(
            503 if len(attempts) == 1 else 200, json={"status": "completed"}
        )

    monkeypatch.setattr(runner.time, "sleep", lambda _: None)
    with httpx.Client(
        base_url="https://example.test", transport=httpx.MockTransport(transport)
    ) as client:
        assert (
            runner.publish_saved(client, "saved-run", result())["status"] == "completed"
        )
    assert len(attempts) == 2


def test_expired_saved_result_does_not_block_future_reviews(tmp_path):
    import httpx
    from backend.scripts.intelligence_review import recover_pending

    directory = tmp_path / "expired-run"
    directory.mkdir()
    pending = directory / "publication-pending.json"
    pending.write_text(json.dumps({"run_id": "expired-run", "result": result()}))

    def transport(request):
        return httpx.Response(409, json={"detail": "Run lease expired"})

    with httpx.Client(
        base_url="https://example.test", transport=httpx.MockTransport(transport)
    ) as client:
        assert recover_pending(client, tmp_path) == ["expired-run"]
    assert not pending.exists()
    assert (directory / "publication-expired.json").exists()


def test_preview_generation_is_separate_from_eastern_daily_delivery(
    runtime, monkeypatch
):
    r, user = runtime
    monkeypatch.setattr(r, "_decorate_dashboard_items", lambda *_: [])
    early = datetime(2026, 12, 12, 6, tzinfo=timezone.utc)
    due = datetime(2026, 12, 12, 13, tzinfo=timezone.utc)
    report = intel.generate_report(r, user, now=early, force=True)
    assert report
    assert not intel.rows(r.storage, "SELECT * FROM intelligence_notices")
    assert intel.queue_daily_report(r, user, early) is None
    assert intel.queue_daily_report(r, user, due) == report
    assert intel.queue_daily_report(r, user, due) is None
    notices = intel.rows(r.storage, "SELECT * FROM intelligence_notices")
    assert len(notices) == 1
    saved = intel.rows(r.storage, "SELECT * FROM intelligence_reports")[0]
    assert json.loads(saved["content_json"])["generated_at"] == due.isoformat()
    assert "?report=" in json.loads(notices[0]["payload_json"])["url"]


def test_legacy_report_projection_keeps_complete_technical_content():
    from backend.intelligence_api import content_for_presentation

    old = {
        "conclusion": "A meaningful first sentence. " * 80,
        "incomplete": True,
        "findings": [{"evidence": "Complete supporting text"}],
    }
    projected = content_for_presentation(old)
    assert projected["conclusion"] == old["conclusion"]
    assert projected["findings"] == old["findings"]
    assert len(projected["briefing"]["summary"]) <= 360
    assert projected["briefing"]["legacy_excerpt"]
    assert "briefing" not in old


def test_new_report_uses_shared_briefing_and_limits_eligible_opportunities(
    runtime, monkeypatch
):
    r, user = runtime
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: snapshot())
    run = intel.start_run(r, user, "structured-briefing", "supported-model")
    analysis = result()
    analysis["briefing"] = {
        "headline": "Check repair scope before buying",
        "summary": "Some attractive listings omit extra defects. Verify the full repair scope before acting on their estimates.",
        "market_observation": "Search attribution does not establish marketplace recall.",
        "attention": ["Check charging-port damage."],
        "uncertainty": "Repair and resale outcomes are unverified.",
        "notification": "Extra defects may erase the apparent margin. Verify repair scope first.",
    }
    intel.finish_run(r, user, run["run_id"], run["lease_token"], result=analysis)
    listings = [
        {
            "item_id": str(i),
            "estimated_profit": i,
            "profit_low": 0,
            "profit_high": i + 100,
            "alert_decision": {"eligible": True},
            "parts_pricing_status": "estimated",
        }
        for i in range(5)
    ]
    listings.append(
        {
            "item_id": "blocked",
            "estimated_profit": 9999,
            "alert_decision": {"eligible": False},
        }
    )
    monkeypatch.setattr(r, "_decorate_dashboard_items", lambda *_: listings)
    key = intel.generate_report(r, user, force=True)
    report = json.loads(
        intel.rows(
            r.storage,
            "SELECT content_json FROM intelligence_reports WHERE id=?",
            (key,),
        )[0]["content_json"]
    )
    assert report["briefing"] == analysis["briefing"]
    assert len(report["opportunities"]) == 3
    assert all(
        o["item_id"] != "blocked" and o["profit_low"] == 0
        for o in report["opportunities"]
    )
    assert not report[
        "daily_discoveries"
    ]  # Existing routine developer evidence is not a significant daily discovery.


def test_significant_discoveries_are_independent_deduplicated_and_prioritized(
    runtime, monkeypatch
):
    r, user = runtime
    supplied = snapshot()
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: supplied)
    now = intel.utcnow()

    def publish(key, significance="notable", material=False, confidence="medium"):
        started = intel.start_run(r, user, key, "supported-model")
        analysis = result()
        analysis["input_digest"] = intel.review_digest(supplied)
        analysis["findings"][0].update(
            significance=significance,
            confidence=confidence,
            material_change=material,
            notification_reason="A newly confirmed omitted repair changes the purchasing decision.",
        )
        intel.finish_run(
            r, user, started["run_id"], started["lease_token"], result=analysis
        )
        return started["run_id"]

    first = publish("notable-new")
    intel.queue_discovery_notices(r, user["id"], first, now)
    intel.queue_discovery_notices(r, user["id"], first, now)
    notices = intel.rows(r.storage, "SELECT * FROM intelligence_notices")
    assert len(notices) == 1
    finding_id = intel.finding_rows(r.storage, user["id"])[0]["id"]
    assert json.loads(notices[0]["payload_json"])["url"] == "/?discovery=" + finding_id
    supplied["records"][0]["content_hash"] = "h2"
    ordinary = publish("ordinary-recurrence")
    intel.queue_discovery_notices(r, user["id"], ordinary, now + timedelta(hours=1))
    assert len(intel.rows(r.storage, "SELECT * FROM intelligence_notices")) == 1

    supplied["records"][0]["content_hash"] = "h3"
    escalation = publish("urgent-escalation", "urgent", True)
    # Urgent requires high confidence, not a merely medium-confidence hypothesis.
    intel.queue_discovery_notices(r, user["id"], escalation, now + timedelta(hours=2))
    assert len(intel.rows(r.storage, "SELECT * FROM intelligence_notices")) == 1

    supplied["records"][0]["content_hash"] = "h4"
    urgent = publish("high-confidence-escalation", "urgent", True, "high")
    intel.queue_discovery_notices(r, user["id"], urgent, now + timedelta(hours=3))
    intel.queue_discovery_notices(r, user["id"], urgent, now + timedelta(hours=4))
    assert len(intel.rows(r.storage, "SELECT * FROM intelligence_notices")) == 2


def test_research_detail_and_developments_are_user_scoped_and_hide_lease(
    runtime, monkeypatch
):
    r, user = runtime
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: snapshot())
    run = intel.start_run(r, user, "research-read-scope", "supported-model")
    intel.finish_run(r, user, run["run_id"], run["lease_token"], result=result())
    client = TestClient(r.app)
    token = client.post(
        "/auth/login", json={"email": user["email"], "password": "test-password"}
    ).json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    path = "/intelligence/runs/" + run["run_id"]
    assert client.get(path).status_code == 401
    detail = client.get(path, headers=headers).json()
    assert "lease_token" not in json.dumps(detail)
    assert detail["result"]["daily_conclusion"] == result()["daily_conclusion"]
    assert client.get("/intelligence/runs/other", headers=headers).status_code == 404
    events = client.get("/intelligence/developments", headers=headers).json()[
        "developments"
    ]
    finding = client.get(
        "/intelligence/findings/" + events[0]["finding_id"], headers=headers
    )
    assert finding.status_code == 200
    assert (
        client.get("/intelligence/findings/other", headers=headers).status_code == 404
    )


def test_current_health_context_distinguishes_recovery_from_historical_skips(runtime):
    r, user = runtime
    r.storage.upsert_push_subscription(
        user_id=user["id"],
        endpoint_hash="safe-test-hash",
        endpoint="encrypted-endpoint",
        p256dh="encrypted-key",
        auth="encrypted-auth",
        device_label="Test phone",
    )
    device = r.storage.list_push_subscriptions(user["id"])[0]
    r.storage.record_push_delivery(
        user_id=user["id"],
        subscription_id=device["id"],
        item_id=None,
        scan_cycle_id=None,
        notification_tier="TEST",
        status="accepted",
        provider_status=201,
    )
    context = intel.current_operational_context(r, user)
    assert context["active_push_devices"] == 1
    assert context["push_reenrollment_required"] is False
    assert context["last_push_provider_acceptance_at"]
    assert "encrypted-endpoint" not in json.dumps(context)
    assert context["provider_acceptance_is_phone_display_proof"] is False


def test_daily_notification_leads_with_the_shared_practical_conclusion():
    from backend.intelligence_presentation import report_notice

    content = {
        "incomplete": True,
        "briefing": {
            "headline": "Hidden repair costs need checking",
            "summary": "A charging-port fault is missing from an attractive repair estimate. Verify the complete repair before buying.",
            "notification": "Provider acceptance resumed; technical health caveats follow.",
        },
    }
    notice = report_notice(content, "today", "Report")
    assert "charging-port" in notice["body"]
    assert "Provider acceptance" not in notice["body"]
    assert notice["url"] == "/?report=today"


def test_daily_notable_change_survives_a_later_routine_recurrence(runtime, monkeypatch):
    r, user = runtime
    supplied = snapshot()
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: supplied)
    monkeypatch.setattr(r, "_decorate_dashboard_items", lambda *_: [])
    for key, significance in [
        ("material-change", "notable"),
        ("routine-followup", "routine"),
    ]:
        supplied["records"][0]["content_hash"] = key
        started = intel.start_run(r, user, key, "supported-model")
        review = result()
        review["input_digest"] = intel.review_digest(supplied)
        review["findings"][0].update(
            significance=significance,
            material_change=significance == "notable",
            practical_impact="An omitted repair threatens the margin.",
        )
        intel.finish_run(
            r, user, started["run_id"], started["lease_token"], result=review
        )
    key = intel.generate_report(r, user, force=True)
    content = json.loads(
        intel.rows(
            r.storage,
            "SELECT content_json FROM intelligence_reports WHERE id=?",
            (key,),
        )[0]["content_json"]
    )
    assert len(content["daily_discoveries"]) == 1
    assert content["daily_discoveries"][0]["significance"] == "notable"
    assert (
        content["daily_discoveries"][0]["brief"]["impact"]
        == "An omitted repair threatens the margin."
    )


def test_host_monitor_is_independent_and_recovers_without_claiming_ai_execution(
    runtime, monkeypatch
):
    r, user = runtime
    now = datetime(2026, 12, 12, 5, tzinfo=timezone.utc)
    monkeypatch.setattr(intel, "utcnow", lambda: now)
    monkeypatch.setattr(r, "_decorate_dashboard_items", lambda *_: [])
    client = TestClient(r.app)
    token = client.post(
        "/auth/login", json={"email": user["email"], "password": "test-password"}
    ).json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    payload = {"host_id": "windows:" + "a" * 32}
    assert client.post("/intelligence/host-heartbeat", json=payload).status_code == 401
    assert (
        client.post(
            "/intelligence/host-heartbeat", headers=headers, json=payload
        ).json()["state"]
        == "recent_contact"
    )
    assert intel.health(r.storage, user["id"])["last_success_at"] is None
    later = now + timedelta(minutes=46)
    assert intel.host_health(r.storage, user["id"], later)["state"] == "overdue"
    asyncio.run(intel.housekeeping(r, now=later))
    asyncio.run(intel.housekeeping(r, now=later))
    notices = intel.rows(
        r.storage,
        "SELECT * FROM intelligence_notices WHERE event_key LIKE 'research-host-overdue:%'",
    )
    assert len(notices) == 1
    monkeypatch.setattr(intel, "utcnow", lambda: later)
    assert (
        client.post(
            "/intelligence/host-heartbeat", headers=headers, json=payload
        ).json()["state"]
        == "recent_contact"
    )
    assert intel.health(r.storage, user["id"])["last_success_at"] is None


def test_live_host_contact_does_not_hide_failed_or_overdue_ai(runtime, monkeypatch):
    r, user = runtime
    initial = datetime(2026, 12, 12, 5, tzinfo=timezone.utc)
    monkeypatch.setattr(intel, "utcnow", lambda: initial)
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: snapshot())
    started = intel.start_run(r, user, "ai-before-outage", "supported-model")
    intel.finish_run(
        r, user, started["run_id"], started["lease_token"], result=result()
    )
    later = initial + timedelta(hours=9)
    r.storage.acquire_worker_lease(
        "intelligence-host:" + str(user["id"]),
        "windows:" + "b" * 32,
        hostname="test-host",
        process_id=0,
        now=later.isoformat(),
        expires_at=(later + timedelta(minutes=45)).isoformat(),
    )
    health = intel.health(r.storage, user["id"], later)
    assert health["host"]["state"] == "recent_contact"
    assert health["state"] == "stale"


def test_validation_is_owner_only_durable_and_does_not_advance_research_cursor(
    runtime, monkeypatch
):
    r, user = runtime
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: snapshot())
    run = intel.start_run(r, user, "hypothesis-to-validate", "supported-model")
    intel.finish_run(r, user, run["run_id"], run["lease_token"], result=result())
    finding = intel.finding_rows(r.storage, user["id"])[0]
    client = TestClient(r.app)
    token = client.post(
        "/auth/login", json={"email": user["email"], "password": "test-password"}
    ).json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    scoped = client.post("/intelligence/credentials", headers=headers).json()["token"]
    payload = {
        "outcome": "qualified",
        "evidence": "The positive cash floor and negative reserve-adjusted floor use different explicitly identified calculation bases.",
        "recommendation": "Label the reserve-adjusted decision basis before changing any thresholds.",
        "regression_test": "Replay the same values and verify arithmetic is unchanged while the explanation names the reserve.",
        "listing_ids": ["item-1"],
        "code_references": ["backend/scorer.py:_manual_review_reasons"],
        "replay_digest": "a" * 64,
    }
    path = "/intelligence/findings/" + finding["id"] + "/validation"
    assert (
        client.post(
            path, headers={"X-Notifierr-Intelligence-Token": scoped}, json=payload
        ).status_code
        == 401
    )
    cursor = intel.rows(r.storage, "SELECT * FROM intelligence_evidence")
    success = intel.health(r.storage, user["id"])["last_success_at"]
    assert client.post(path, headers=headers, json=payload).json()["recorded"]
    assert not client.post(path, headers=headers, json=payload).json()["recorded"]
    annotated = intel.finding_rows(r.storage, user["id"])[0]
    assert annotated["finding"]["research_validation"]["outcome"] == "qualified"
    assert annotated["finding"]["evidence"] == result()["findings"][0]["evidence"]
    assert intel.rows(r.storage, "SELECT * FROM intelligence_evidence") == cursor
    assert intel.health(r.storage, user["id"])["last_success_at"] == success
    assert (
        len(
            client.get(
                "/intelligence/findings/" + finding["id"] + "/history", headers=headers
            ).json()["history"]
        )
        == 2
    )


def test_replay_export_freezes_only_scoped_source_and_nonsecret_context(
    runtime, monkeypatch
):
    r, user = runtime
    monkeypatch.setattr(intel, "build_snapshot", lambda *_: snapshot())
    run = intel.start_run(r, user, "replay-export-source", "supported-model")
    intel.finish_run(r, user, run["run_id"], run["lease_token"], result=result())
    monkeypatch.setattr(
        r,
        "_item_detail_payload",
        lambda *_: {
            "item": {
                "item_id": "item-1",
                "title": "iPhone 13 128GB Cracked Screen",
                "raw_description": "Phone included.",
                "price": 30,
                "shipping": 0,
                "total_cost": 30,
                "user_note": "private note excluded",
            }
        },
    )
    monkeypatch.setattr(
        r.storage,
        "list_decision_traces_for_item",
        lambda *args, **kwargs: [
            {"user_id": user["id"], "trace": {"owned": True}},
            {"user_id": 999, "trace": {"private": "other-user"}},
        ],
    )
    monkeypatch.setattr(
        r,
        "_build_user_pricing_context",
        lambda *_: SimpleNamespace(repair_values={}, resale_research={}),
    )
    resolved = SimpleNamespace(
        min_score_to_alert=70,
        min_profit_to_alert=75,
        risky_score_range=(35, 69.99),
        max_alert_item_age_minutes=180,
        notification_settings={"_resolved_webhook_url": "secret-sentinel"},
    )
    monkeypatch.setattr(r, "_resolve_effective_user_settings", lambda *_: resolved)
    client = TestClient(r.app)
    token = client.post(
        "/auth/login", json={"email": user["email"], "password": "test-password"}
    ).json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    assert client.get("/intelligence/replay-export").status_code == 401
    response = client.get("/intelligence/replay-export", headers=headers)
    assert response.status_code == 200
    exported = response.json()
    assert len(exported["cases"]) == 1
    assert exported["cases"][0]["historical_decisions"] == [
        {"user_id": user["id"], "trace": {"owned": True}}
    ]
    assert (
        "secret-sentinel" not in response.text
        and "private note" not in response.text
        and "other-user" not in response.text
    )


def test_search_overlap_uses_actual_returned_sets_and_excludes_other_users(
    runtime, monkeypatch
):
    r, user = runtime
    other = r.storage.create_user(
        email="other-query-owner@example.test",
        password_hash="unused",
        baseline_keywords=[],
    )
    monkeypatch.setattr(r, "ROTATING_SEARCH_MODELS", ("iPhone 13",))
    monkeypatch.setattr(r, "ROTATING_SEARCH_PHRASES", ("bad battery",))
    for ident, uid in [
        ("common", user["id"]),
        ("narrow-only", user["id"]),
        ("private", other["id"]),
    ]:
        r.storage.upsert_user_item(
            uid,
            {
                "item_id": ident,
                "title": "Apple iPhone 13 128GB Cracked Screen",
                "price": 30,
                "shipping": 0,
                "total_cost": 30,
                "condition": "Used",
                "raw_description": "Phone included.",
                "score": 50,
                "status": "risky",
                "model": "iPhone 13",
            },
        )
    run = r.storage.create_shared_scan_run(
        mode="test", triggered_by_user_id=user["id"], active_users=1, unique_searches=3
    )
    for keyword, ids in [
        ("broad", ["common"]),
        ("iPhone 13 bad battery", ["common", "narrow-only", "private"]),
        ("private-user-query", ["common"]),
    ]:
        search = r.storage.record_shared_scan_search(
            run,
            search_signature=keyword,
            keyword=keyword,
            limit_value=25,
            sort_order="newlyListed",
            marketplace_id="EBAY_US",
            subscribed_user_count=1,
            items_returned=len(ids),
        )
        r.storage.record_shared_scan_results(search, ids)
    now = intel.utcnow()
    summary = intel.search_research_context(
        r,
        user["id"],
        ["broad"],
        (now - timedelta(days=1)).isoformat(),
        (now + timedelta(seconds=1)).isoformat(),
    )
    queries = {q["keyword"]: q for q in summary["queries"]}
    assert set(queries) == {"broad", "iPhone 13 bad battery"}
    assert queries["broad"]["observed_only_for_this_query"] == 0
    assert queries["iPhone 13 bad battery"]["observed_only_for_this_query"] == 1
    assert queries["iPhone 13 bad battery"]["observed_distinct_owner_listings"] == 2
    assert summary["observed_distinct_owner_listings"] == 2
    assert not summary["truncated"]


def test_operational_checkpoints_do_not_replace_elapsed_history_with_a_clock(
    runtime, monkeypatch
):
    r, user = runtime
    start = datetime(2026, 12, 12, 5, tzinfo=timezone.utc)
    r.storage.acquire_worker_lease(
        "intelligence-host:" + str(user["id"]),
        "windows:" + "a" * 32,
        hostname="test",
        process_id=0,
        now=start.isoformat(),
        expires_at=(start + timedelta(minutes=45)).isoformat(),
    )
    later = start + timedelta(hours=25)
    monkeypatch.setattr(
        r.storage,
        "list_scan_cycles",
        lambda **kwargs: [
            {
                "mode": "manual",
                "status": "completed",
                "started_at": start.isoformat(),
                "finished_at": later.isoformat(),
            }
        ],
    )
    result = intel.operational_checkpoints(r.storage, user["id"], later)
    assert result["soak"]["state"] == "insufficient_history"
    assert result["soak"]["background_cycles"] == 0
    assert result["daily"]["phone_display_verified"] is False


def test_natural_daily_checkpoint_excludes_operator_preview_and_records_once(
    runtime, monkeypatch
):
    r, user = runtime
    now = datetime(2026, 12, 12, 13, 1, tzinfo=timezone.utc)
    for key in ["report-verification:preview", "daily:2026-12-12"]:
        intel.write(
            r.storage,
            "INSERT INTO intelligence_notices (id,user_id,event_key,channel,status,payload_json,next_attempt_at,created_at,updated_at) VALUES (?,?,?,'push:4','accepted','{}',?,?,?)",
            (key, user["id"], key, now.isoformat(), now.isoformat(), now.isoformat()),
        )
    result = intel.operational_checkpoints(r.storage, user["id"], now)
    assert result["daily"]["state"] == "verified_provider_dispatch"
    intel.record_operational_checkpoints(r, user["id"], now)
    intel.record_operational_checkpoints(r, user["id"], now)
    assert (
        len(
            intel.rows(
                r.storage,
                "SELECT * FROM intelligence_notices WHERE event_key LIKE 'checkpoint:daily:%'",
            )
        )
        == 1
    )
    intel.write(
        r.storage, "DELETE FROM intelligence_notices WHERE event_key='daily:2026-12-12'"
    )
    assert (
        intel.operational_checkpoints(r.storage, user["id"], now)["daily"]["state"]
        == "awaiting_dispatch"
    )


def test_soak_requires_real_background_span_and_four_distinct_scheduled_slots(
    runtime, monkeypatch
):
    r, user = runtime
    start = datetime(2026, 12, 12, 5, tzinfo=timezone.utc)
    r.storage.acquire_worker_lease(
        "intelligence-host:" + str(user["id"]),
        "windows:" + "a" * 32,
        hostname="test",
        process_id=0,
        now=start.isoformat(),
        expires_at=(start + timedelta(minutes=45)).isoformat(),
    )
    cycles = [
        {
            "mode": "shared_background",
            "status": "completed",
            "started_at": (start + timedelta(minutes=10 * i)).isoformat(),
            "finished_at": (start + timedelta(minutes=10 * i, seconds=30)).isoformat(),
        }
        for i in range(145)
    ]
    monkeypatch.setattr(r.storage, "list_scan_cycles", lambda **kwargs: cycles)
    end = start + timedelta(hours=24, minutes=1)
    assert (
        intel.operational_checkpoints(r.storage, user["id"], end)["soak"]["state"]
        == "attention_required"
    )
    for index, key in enumerate(
        ["2026-12-12-1", "2026-12-12-2", "2026-12-12-3", "2026-12-13-0"]
    ):
        at = (start + timedelta(hours=5 + 6 * index)).isoformat()
        intel.write(
            r.storage,
            "INSERT INTO intelligence_runs (id,user_id,request_key,model,status,started_at,heartbeat_at,finished_at,evidence_json,result_json,error,lease_token) VALUES (?,?,?,'test','completed',?,?,?,'{}','{}','','test-token')",
            (key, user["id"], key, at, at, at),
        )
    assert (
        intel.operational_checkpoints(r.storage, user["id"], end)["soak"]["state"]
        == "verified_execution_history"
    )
    assert (
        intel.operational_checkpoints(
            r.storage, user["id"], start + timedelta(hours=23)
        )["soak"]["state"]
        == "pending_time"
    )
    cycles[40]["status"] = "failed"
    assert (
        intel.operational_checkpoints(r.storage, user["id"], end)["soak"]["state"]
        == "attention_required"
    )


def test_catchup_does_not_consume_next_anchored_schedule_period():
    from backend.scripts.intelligence_review import execution_key

    catchup = datetime(2026, 12, 12, 20, 20, tzinfo=timezone.utc)
    scheduled = datetime(2026, 12, 12, 22, 29, 29, tzinfo=timezone.utc)
    anchor = "2026-12-12T04:29:29+00:00"
    assert execution_key(catchup) == execution_key(
        scheduled
    )  # Reproduced legacy defect.
    assert execution_key(catchup, anchor) != execution_key(scheduled, anchor)
    assert execution_key(scheduled, anchor) == execution_key(
        scheduled + timedelta(minutes=1), anchor
    )
    assert execution_key(scheduled, anchor).endswith(":3")


def test_selected_soak_baseline_cannot_substitute_for_missing_execution_history(
    runtime,
):
    r, user = runtime
    now = intel.utcnow()
    client = TestClient(r.app)
    token = client.post(
        "/auth/login", json={"email": user["email"], "password": "test-password"}
    ).json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    payload = {
        "release_ref": "8e70b8f",
        "since": (now - timedelta(hours=25)).isoformat(),
    }
    assert (
        client.post("/intelligence/checkpoints/baseline", json=payload).status_code
        == 401
    )
    answer = client.post(
        "/intelligence/checkpoints/baseline", headers=headers, json=payload
    ).json()
    assert answer["soak"]["state"] == "insufficient_history"
    assert answer["soak"]["background_cycles"] == 0
    assert (
        client.post(
            "/intelligence/checkpoints/baseline",
            headers=headers,
            json={**payload, "since": (now + timedelta(hours=1)).isoformat()},
        ).status_code
        == 422
    )
