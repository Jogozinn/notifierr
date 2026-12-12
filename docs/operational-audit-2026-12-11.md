# Notifierr operational audit and release checkpoint — December 11, 2026

## Scope and release status

The user requested the autonomous intelligence release, then explicitly chose **stop after the operational audit and plan**. No application code, scoring rules, deployment configuration, or schedules were changed. This document is the audit handoff, not a completed release or the requested automated daily intelligence report.

Production was inspected using the owner's signed-in browser and the existing research export credential. Secrets, session tokens, push endpoints, and webhook values are intentionally omitted. A real phone push test was authorized, dispatched, persisted, and confirmed by the user while the phone app was closed.

## Verified production state

| Question | Evidence and conclusion |
| --- | --- |
| Hosted application | Frontend: `https://notifierr.notifierr.workers.dev/`. API: `https://p01--notifierr-api--z928s7lw8hps.code.run`. Both production health endpoints returned HTTP 200. Readiness proves API/database readiness, not scanner or notification health. |
| Last successful background scan at inspection | Cycle **9809**, started `2026-12-12T02:50:27.461945+00:00`, completed `2026-12-12T02:51:06.257056+00:00`: **December 11 at 9:51:06 PM Eastern**. Mode `shared_background`; worker hostname identifies a hosted `notifierr-scan` job. |
| Autonomous scan continuity | The latest 500 cycle records included **144 background cycles in the preceding 24 hours, all completed**. Maximum start-to-start gap: **621.97 seconds**. No gap exceeded two ten-minute intervals plus the existing 60-second grace. This verifies that observed window, not indefinite future operation. |
| Scanner health discrepancy | `/admin/scanner/status` reported `state=disabled`, while production history showed successful hosted scans every ten minutes. `/admin/polling/status` exposed `background_poll_env_enabled=false`; the scan records had `background_poll_enabled=true`. The API and scanner disagree on configuration, and a one-shot cron has no permanent lease between jobs. Do not interpret the API's process-local enablement as proof the hosted cron stopped. |
| Phone push before intervention | Push was configured and enabled, but there were **zero active subscriptions**. The previous iPhone Home Screen subscription, ID **2**, received HTTP **410** on `2026-10-31T19:30:55.731976+00:00` and was invalidated. Recent production notification records explicitly said `push_device_not_subscribed`. |
| First re-enable and real test | Re-enabling reused subscription 2. The real `/push/test` returned HTTP 502; persisted delivery record **1401** recorded provider HTTP **410** at `2026-12-12T02:57:15.584696+00:00`. This was a failed test, not a delivered notification. |
| Successful phone recovery | The user selected **Disable this device**, then **Enable on this device**, creating subscription **4**, and closed the app. The next real test selected one device and received provider HTTP **201**. Delivery record **1404** records acceptance at `2026-12-12T02:58:30.031387+00:00` (**9:58 PM Eastern**). The user then explicitly confirmed that the notification appeared while the app was closed. This combines provider evidence with actual human observation. |
| Final phone readiness | An authenticated recheck returned `alerts_enabled=true`, `push_enabled=true`, `push_ready=true`, `active_push_subscriptions=1`, `notification_ready=true`, and no blocking reason. |
| Discord | Production had `discord_enabled=false`, no configured user webhook, and no configured global webhook. Discord was unavailable as a delivery channel. No Discord message was sent, and provider delivery was not tested. A local `.env` webhook does not establish production configuration. |
| Research synchronization | The authenticated production research index and local download directory both contained **67 daily bundles**, through listing day **2026-12-09**. Latest indexed update: `2026-12-11T07:00:31.210341+00:00`. Local sync completed on December 11. Archival intentionally waits **36 hours**, so the listing-day lag alone does not prove scanning is stale. |
| Last completed AI review | Local review state records completion at `2026-12-05T02:20:53.285680+00:00` (**December 4 at 9:20 PM Eastern**). The report is `audit/recommendations/2026-12-04-211759.md`. Twelve bundles currently differ from the saved reviewed hashes. |
| AI findings/report publication | Completed analysis exists as local Markdown under `audit/recommendations/`. The inspected schema and deployed OpenAPI expose no dedicated AI findings, AI execution, or daily intelligence report persistence/publication routes. The mobile site cannot retrieve those local reports through the existing API. |

### Production activity sample

Calculated in deterministic Python from the authenticated cycle export. Observation time: `2026-12-12T02:56:43.640987+00:00`; window begins exactly 24 hours earlier.

- Completed background scans: **144**.
- Search results returned: **21,750**, including repeated listings across searches/cycles; this is not a unique-listing count.
- Sum of new listings found: **484**.
- Scoring operations: **532**, including rescoring; this is not necessarily 532 unique listings.
- Scored buckets: **138 avoid, 17 review, 316 needs_data, 24 good, 28 profitable, 9 watch**.
- Scan-record alert attempts: **0**; alerts sent: **0**. Recent delivery records show unavailable push subscriptions, and Discord was disabled. A profitable bucket alone does not establish alert eligibility or a realized opportunity.

These observations do not establish recall, realized profit, or an actual missed purchase. No outcome or scoring rules were modified.

## Confirmed AI execution failures

1. The original local Codex automation `notifierr-learning-audit` is **PAUSED**. Its saved recurrence is every six hours. Its old prompt permits automatically applying narrowly scoped rules, which conflicts with the current request for reviewable proposals only; do not simply resume it unchanged.
2. The replacement Windows task **Notifierr - Codex Review** is enabled for **Tuesday and Friday at 7:15 AM**, not every six hours. Its latest inspected task result was **1** (failure).
3. **Notifierr - Research Sync** runs at daily **7 AM** and logon. It synchronizes first, then invokes a catch-up review when the last successful review is at least 72 hours old. Consequently, successful synchronization can still leave the overall Windows task failed when AI execution fails.
4. The replacement runner does not pin an account-supported model. December 10 and 11 logs show it inheriting **`gpt-6.2-sol`**, rejected with HTTP 400 / `model_not_found`: unsupported for the authenticated ChatGPT account. This is an execution failure, not evidence that a research review completed.
5. The actual runner and preparation helper live outside the repository at `C:\Users\Jogo\AppData\Local\Notifierr\Automation\`. The inspected runner saves Markdown locally and explicitly instructs Codex not to send notifications or modify the production database. No result-publication step follows it.
6. The old automation notification policy is `failed_runs_only`. Its enablement and local report files are independent of production mobile push readiness.

### Why unchanged research can be repeated

The preparation helper records SHA-256 hashes of entire compressed bundle files. Production exports include a fresh summary `generated_at` value on every download. Two consecutive authenticated exports for **2026-12-09** were compared:

- All **269 evidence rows were identical**.
- Summary timestamps differed (`2026-12-12T02:50:33.557024+00:00` versus `2026-12-12T02:50:33.755546+00:00`).
- The compressed-file hashes differed.

Thus a regenerated or redownloaded bundle can appear unreviewed without changes to its evidence rows. Additionally, when one row changes, the current helper reviews the selected day's records again, and its prepared inputs do not include a durable prior-finding ledger. The instruction to preserve rejected hypotheses in prose is insufficient for reliable finding deduplication.

## Other implementation findings and boundaries

- `frontend/src/push.js` reuses `pushManager.getSubscription()` whenever it exists. `PushSettings.jsx` treats local subscription existence as device readiness. Neither establishes that the server/provider still accepts that subscription. The failed re-enable/test followed by successful unsubscribe/re-subscribe reproduces this recovery weakness.
- Existing push delivery records distinguish selection, attempted dispatch, provider acceptance, and invalidation. There is no service-worker display/click acknowledgement to the backend. Human confirmation was necessary for this audit's actual phone-delivery claim.
- `_send_alert_notification` combines Discord and push into one success if either channel succeeds. The combined destination and dedupe path can suppress a later retry for the failed channel. This is a code-level risk, not the proven cause of this account's current outage: Discord was disabled and its phone subscription was invalid.
- The local Windows **Notifierr** service task was also running. A PostgreSQL-enforced **READ ONLY** query showed its separate Neon database at Alembic revision `20261009_0012`, with desktop worker cycle **5022** completed at `2026-12-12T02:47:59.782447+00:00`. This differs from hosted cycle history. There are two active scanner installations backed by separate databases; their leases cannot coordinate with each other. Whether they share an eBay account or both remain desired was not verified. Do not treat local state as hosted production evidence or stop either installation without resolving that purpose.
- Hosted retention most recently completed at `2026-12-11T07:00:42.542890+00:00`. The user asked for an 8 AM Eastern intelligence report; the existing retention schedule is not evidence such a report is generated.
- Provider-level Northflank job configuration and secret management were not inspected directly. Persisted hosted cycle history verifies actual recurring execution; it does not verify every provider setting. Production schema revision was not read directly from PostgreSQL; API readiness passed and database-backed APIs worked.
- Existing unrelated frontend changes and untracked audit material were preserved.

## Focused implementation plan — not executed

1. **Push recovery and truthful health.** Extend existing subscription status handling so an invalid server subscription triggers explicit unsubscribe/re-subscribe; display readiness based on the current device's server state. Preserve the design. Align the API enablement setting with the hosted scanner and make status account for one-shot cron execution. Check the purpose of the desktop scanner before changing its schedule. Add regression coverage for invalid subscriptions and observer-versus-worker status.
2. **Independent durable dispatch.** Extend the current notification attempt/claim mechanism for per-channel retries, crash recovery, and duplicate prevention. Distinguish provider acceptance, service-worker display evidence, and user acknowledgement. Reuse push and Discord for deal, discovery, report, and failure events; do not introduce another notification service. Add regression cases for Discord succeeding while push fails and for expired devices.
3. **Durable intelligence integration.** Add reversible SQLite/PostgreSQL migrations for AI execution health, structured evidence-backed findings, prior-finding identity/status, and report persistence. Add restricted authenticated submission and user-scoped read APIs. Use stable evidence fingerprints excluding export timestamps/compression, incremental record selection, bounded batches, and a completion cursor that advances only after results persist. Include accepted, rejected, borderline, and insufficient-data records plus relevant historical evidence.
4. **Restore the authenticated six-hour runner.** Bring the existing runner/preparation instructions into version control, explicitly select a model supported by the authenticated account, and validate a real successful run. Keep calculations in Python and contextual interpretation in Codex. Persist start/failure/completion state and findings with listing identifiers, evidence, confidence, actionable proposals, and new-versus-previously-reported status. Supply prior findings to subsequent reviews. Require review and regression proposals for scoring changes; remove the old automatic-application instruction. Use a supported local scheduling tool where available; otherwise repair the existing Windows execution mechanism. Do not add paid API usage.
5. **Daily report at 8 AM Eastern.** Use the existing scheduled scanner invocation to claim due report work, avoiding a third hosted recurring job. Persist one report per user/Eastern date with scanner health, listing/classification statistics, linked opportunities, possible misses, significant patterns, proposals, and AI/notification health. Send a notification even for zero-opportunity days. Expose stored reports through the current mobile site with a minimal addition to its existing structure. Surface stale AI results explicitly. Use `America/New_York` for daylight-saving behavior.
6. **Release verification and handoff.** Run backend tests, frontend tests/build, reversible migration checks, and the accelerated reliability soak, with eBay mocked in automated tests. Deploy only through the existing hosting path and verify scan → score → incremental synchronization → real AI review → persisted findings → persisted report → notification against available production data. Confirm phone display with the website closed. Update deployment/automation instructions and the release checkpoint; record authorization or deployment blockers and a real-soak follow-up. No paid infrastructure or production scoring changes are authorized by this plan.

## Validation performed and remaining work

Performed: authenticated production API inspection; 500-cycle history export and Python calculations; production/local research index comparison; identical-evidence/different-hash reproduction; Windows task schedule/result inspection; local runner/log/state inspection; read-only Neon metadata query; failed real push reproduction; successful real push dispatch and user confirmation; final production notification-readiness check.

The audit document passed UTF-8, trailing-whitespace, and final-newline checks. Repository-wide `git diff --check` reported a pre-existing extra blank line at EOF in the user's modified `frontend/src/styles.css:4143`; that unrelated file was left untouched.

Initial sandbox network calls failed, then explicit read-only network access succeeded. The first Neon connection was rejected because its pooler disallows `statement_timeout` in startup options; a transaction-scoped `SET LOCAL` inside `BEGIN READ ONLY` succeeded. Neither event is evidence of a production database outage.

Application tests/builds, migration changes, accelerated soak, deployments, AI model repairs, schedule changes, Discord setup, and the requested first persisted daily intelligence report were **not performed** because the user explicitly limited this turn to the operational audit and plan. The autonomous intelligence release is **incomplete**. Phone push alone is now verified operational after device re-enrollment; automatic recovery from another expired subscription remains an implementation task.

## Authorized implementation follow-up

The user subsequently authorized the full release. This audit remains the historical baseline; current implementation, deployment, actual AI/report/phone validation and remaining limits are recorded in [the autonomous intelligence release checkpoint](autonomous-intelligence.md).
