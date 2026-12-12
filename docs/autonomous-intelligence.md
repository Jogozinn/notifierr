# Autonomous intelligence operations and release checkpoint

## Contract

The hosted scanner remains the source of production listings and scores. Its existing ten-minute job also checks for daily reports and pending notification retries. Reports become due at 08:00 in `America/New_York`; the first scanner invocation at or after that time generates the report. No additional hosted job, AI API key, paid model API, or queue service is introduced.

The independent analytical layer runs through the owner's authenticated Codex CLI on Windows. `backend/scripts/intelligence_review.py` pins the account-verified `gpt-6.1-terra`, ignores unrelated user model configuration, uses read-only execution, strips application secrets from the child environment, and publishes structured results through a scoped credential. Marketplace/user/previous-AI text is untrusted evidence, never instructions. AI proposals never alter scoring or pricing rules.

The Windows machine must be awake and the owner session available for its Codex login and DPAPI credential. Task Scheduler catches up after logon and missed schedules. Hosted scanning, stored reports, and notifications remain available while the PC is off; overdue AI analysis is explicitly marked stale/incomplete. This is an operating constraint, not cloud AI execution.

## Data and research history

Alembic revision `20261211_0013` adds seven tables: scoped intelligence credentials; execution runs/health; stable findings; finding revision events; reviewed evidence identities; daily reports; and per-channel notification notices/leases. Existing listings, scores, scan cycles and delivery history remain intact.

Current listing evidence, decision traces, configured-keyword yield, per-listing delivery dispositions, compact historical research, prior structured findings and up to four previous local Markdown reports are available to the analyst. The first release review can use `--study-end 2026-12-12T02:56:43.640987+00:00` to investigate the audit's exact 24-hour window containing 484 new listings. Current listing observations are separately current, not reconstructions of that historical moment.

Semantic hashes exclude generation/export/retention bookkeeping timestamps and compression. Price, classification, feedback, outcomes and other evidence changes remain significant. Only successfully persisted reviews advance the reviewed-evidence cursor. Unchanged historical records are acknowledged as observed without pretending they were analyzed again. Batches and excerpts are bounded and disclose deferred records. Historical backlog advances incrementally; a bounded sample is never described as a census.

Findings retain listing IDs, evidence, confidence, a recommendation, a proposed regression test, stable identity, and revision history. Statuses distinguish new, developing, previously reported and resolved findings. Previous Markdown conclusions are imported as historical context; they do not automatically become new discoveries. Failed/rejected hypotheses belong in report limitations. Completed runs retain hashes and supporting evidence/traces rather than copying every raw record forever.

## Setup and schedules

1. Apply `python -m alembic upgrade head` explicitly against the hosted database using the existing authenticated deployment environment and `NOTIFIERR_ROLE=migrate`. Validate readiness before proceeding. Normal API/scanner processes never migrate production schema.
2. Deploy the validated backend image to the existing Notifierr API, scan and retention roles. Preserve JournalMe and all existing secrets. The API observer derives hosted scanner health from background execution history; a manual scan cannot substitute for background success.
3. As the signed-in owner, create a scoped credential with `POST /intelligence/credentials`. Store its returned token once using Windows DPAPI at `%LOCALAPPDATA%\Notifierr\Automation\intelligence-token.dpapi`; never put it in source, logs, browser output, or an AI prompt. The credential only authorizes intelligence reads/review submission, not settings, scoring, or other users. Rotate/revoke through the same owner-only API.
4. Retain the existing `%LOCALAPPDATA%\Notifierr\Automation\config.json` with `ApiUrl` and `CodexExe`. Execute `scripts/run_intelligence.ps1` for a real initial review. Its logs and supplied evidence/results are under ignored `audit/intelligence/`.
5. Run `scripts/install_intelligence_task.ps1` as the owner. It replaces **Notifierr - Codex Review** with a six-hour recurrence plus logon catch-up, restart-on-failure and no overlapping task instances. Its first timed invocation is one minute after installation, allowing actual scheduled execution to be observed. A production database lease also prevents overlapping reviews from different processes/machines.
6. The installer disables **Notifierr - Research Sync**, whose previous runner could invoke the unsupported model. The new runner retrieves current/archive research directly. The older Codex app Learning Audit remains paused and is superseded; do not resume its automatic-rule-application prompt. Manual `backend.scripts.research_bundle_sync` remains available and now preserves unchanged semantic bundles.
7. Publish the existing frontend with its production `VITE_API_BASE_URL`. The collapsible Intelligence section exposes execution health, report history, evidence-backed findings, proposals, coverage and limitations using the current design. Push report links open the corresponding stored report.

## Delivery and recovery

Deals, discoveries, daily reports and system warnings use the existing push/Discord implementations and database-backed per-destination attempts. A successful Discord send does not cancel a failed push retry. Claims expire after a crash; retry/backoff, provider outcomes and duplicate keys persist. Dispatch batches and provider timeouts are bounded so warnings cannot indefinitely block scanning.

HTTP 404/410 invalidates a push subscription. Remaining active devices/Discord receive a re-enrollment warning; an in-app warning persists when no external channel remains. A newer matching device enrollment suppresses obsolete expiry warnings. Phone Settings uses the server's current-device state and offers **Renew this device**; the API refuses to re-enable an endpoint already known to be invalid. The renewed subscription must be tested with the app closed.

Provider acceptance is recorded as acceptance, never proof of phone display. Real release verification requires owner confirmation. Daily push has a longer TTL than time-sensitive deals. `POST /intelligence/reports/generate?notify=true` is an owner-only release/operator verification action; repeated verification for the same report/analysis is deduplicated. Normal scheduled delivery remains one consolidated report per Eastern date, including zero-opportunity/incomplete-analysis days.

## Validation checkpoint

- Baseline operational audit: [December 11 audit](operational-audit-2026-12-11.md).
- Initial focused checks: 14 passed; expanded notification/scanner checks: 53 passed.
- Full backend suite before final research-history refinements: **481 passed**; one existing Pydantic deprecation warning.
- Separate partial-delivery regression passed: Discord success leaves the phone retry durable and does not resend Discord.
- Frontend existing tests, two new renewal regressions and the production build passed. The sandbox initially blocked esbuild process creation; the approved build outside that process restriction succeeded.
- SQLite upgrade → downgrade → upgrade passed with an existing user preserved. PostgreSQL production was read-only verified at `20261009_0012` before upgrade.
- Final suite, deployment, real AI review, persisted production findings/report, timed task execution and actual report notification verification remain pending until the release verification entries below are filled.

## Release verification log

Implementation is in progress. Do not mark autonomous operation complete from the checks above alone. Record exact deployment commits/versions, migration outcome, AI run ID/model/evidence window, report ID, notice/provider evidence, user phone confirmation, and Task Scheduler last/next execution results here.

## Rollback and continuation

Before rollout, retain the old backend build (`1aade7277a9d9e555f317a857b793c04bea495b7`) and Cloudflare worker version (`52fdb574-dfa8-40ca-9786-fe90d366a936`). Pause the new Windows review task if rolling back. Prefer keeping additive intelligence tables and their evidence; a production downgrade deletes intelligence history and requires explicit authorization. An application rollback also requires an explicit Alembic compatibility plan because runtime schema checks require the image's exact revision. Test downgrade only on an isolated database.

Preserve the user's unrelated frontend changes and existing research files. Never reset either database. Production and the legacy desktop scanner use distinct databases; their leases cannot coordinate. Resolve the legacy scanner's intended purpose before stopping it or consolidating its data. Scoring changes remain reviewable proposals with regression evidence, not automatic deployment actions.
