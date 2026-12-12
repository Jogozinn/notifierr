from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any


DEFAULT_POLL_SECONDS = 600
MIN_POLL_SECONDS = 300
MAX_POLL_SECONDS = 1200
STALE_GRACE_SECONDS = 60
SCAN_COMPLETION_GRACE_SECONDS = 120


@dataclass(frozen=True)
class PollInterval:
    configured_seconds: int
    effective_seconds: int
    source: str


def resolve_poll_interval(*, configured: Any, persisted: list[Any] | None = None) -> PollInterval:
    """Persisted enabled-user cadence wins; otherwise environment/config wins; then default."""
    configured_seconds = _bounded(configured, DEFAULT_POLL_SECONDS)
    values = [_bounded(value, configured_seconds) for value in (persisted or [])]
    effective = min(values) if values else configured_seconds
    return PollInterval(configured_seconds, effective, "persisted_user_min" if values else "environment_or_default")


def stale_after_seconds(interval_seconds: int) -> int:
    return (2 * _bounded(interval_seconds, DEFAULT_POLL_SECONDS)) + STALE_GRACE_SECONDS


def scan_success_overdue_after_seconds(interval_seconds: int, successful_cycle: dict[str, Any] | None) -> int:
    """Completion-to-next-start interval plus the prior scan duration and a small completion grace."""
    duration_seconds = 0
    if successful_cycle:
        started = _parse_utc(successful_cycle.get("started_at"))
        finished = _parse_utc(successful_cycle.get("finished_at"))
        if started and finished:
            duration_seconds = max(0, int((finished - started).total_seconds()))
    return _bounded(interval_seconds, DEFAULT_POLL_SECONDS) + duration_seconds + SCAN_COMPLETION_GRACE_SECONDS


def consecutive_cycle_outcomes(cycles: list[dict[str, Any]]) -> tuple[int, int, str | None]:
    failures = 0
    skips = 0
    last_skip_reason: str | None = None
    for cycle in cycles:
        status = str(cycle.get("status") or "")
        if status == "completed":
            break
        if status in {"failed", "abandoned"}:
            failures += 1
        elif status == "skipped":
            skips += 1
            if last_skip_reason is None:
                last_skip_reason = str(cycle.get("skip_reason") or "") or None
    return failures, skips, last_skip_reason


def _parse_utc(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def lease_expiry(now: datetime, interval_seconds: int) -> datetime:
    return now + timedelta(seconds=stale_after_seconds(interval_seconds))


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def observe_cron_execution(payload, latest, successful, *, user_enabled, now):
    """A one-shot cron intentionally has no heartbeat/lease between executions."""
    result = dict(payload)
    interval = int((latest or {}).get("background_poll_seconds") or payload["effective_interval_seconds"])
    grace = stale_after_seconds(interval)
    finished = _parse_utc((successful or {}).get("finished_at"))
    age = (now-finished).total_seconds() if finished else None
    disabled = not user_enabled or (latest or {}).get("skip_reason") == "polling_disabled"
    stale = not disabled and (age is None or age > grace)
    state = "disabled" if disabled else "stopped" if stale else "degraded" if (latest or {}).get("status") == "failed" else "running"
    if not disabled and payload.get("global_scan_lease_state") in {"active", "owned"}:
        state = "scanning"
    result.update(enabled=not disabled, state=state, stale=stale,
                  reason="Polling is disabled for this user" if disabled else "Hosted scheduled execution is overdue" if stale else "Latest scheduled execution failed" if state=="degraded" else "Hosted scheduled execution history is current",
                  disabled_reason="Polling is disabled for this user" if disabled else None,
                  execution_mode="scheduled_job", effective_interval_seconds=interval,
                  stale_after_seconds=grace, last_success_overdue_after_seconds=grace,
                  next_scheduled_at=((_parse_utc((latest or {}).get("started_at"))+timedelta(seconds=interval)).isoformat() if (latest or {}).get("started_at") else None),
                  worker_id=(latest or {}).get("worker_id"))
    return result


def _bounded(value: Any, fallback: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = int(fallback)
    return min(MAX_POLL_SECONDS, max(MIN_POLL_SECONDS, parsed))
