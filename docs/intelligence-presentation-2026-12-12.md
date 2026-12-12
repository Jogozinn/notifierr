# Intelligence presentation and stabilization checkpoint

## Shared research, four views

`ReviewResult.briefing` provides a short headline, executive summary, market observation, owner attention items, uncertainty and notification copy in the **same authenticated research execution**. Full conclusions, alert/search investigations, findings, counterexamples, failed hypotheses and regression proposals remain stored. There is no summarizer execution, paid API dependency or scoring modification.

Findings optionally carry `human_title`, `practical_impact`, `recommended_action`, `counterexamples`, `significance`, `material_change` and `notification_reason`. Missing fields on older findings use bounded excerpts for display. Opening evidence shows the complete saved text and user-scoped revision history.

- **Summary** is the default report destination. It shows the brief, actual operational counts, up to three report-time eligible listings and up to three significant developments since the previous report. One listing is visible initially; additional listings and discovery actions expand on demand. The existing `ItemTable` renders these cards without mutation actions.
- **Discoveries** is the persistent journal. Human titles, impact, status and action lead; evidence, identifiers, counterexamples, regression proposals and historical revisions expand below them. `/?discovery=<finding-id>` selects and focuses the relevant human card.
- **History** lists saved daily reports and recent finding developments. Selecting a report returns to Summary; browser Back/Forward preserves the selected view.
- **Technical** exposes complete saved report content, limitations, failed hypotheses, proposals and findings. The authenticated run/evidence endpoint loads supporting research only on request and never returns the execution lease token.

The report detail API adds a deterministic excerpt briefing when old content lacks one; it does not rewrite the saved research. Both the actual December 11 and newly generated December 12 reports are test fixtures. Structured human text is bounded; full evidence remains accessible.

## Opportunity meaning

Cards distinguish **expected profit**, **conservative profit** and **modeled upside**, with repair uncertainty and an explicit eligibility-at-report-time badge. They do not promote speculative upside to confirmed profit. Sparse older reports show unknown values rather than fictional zero costs or invented current eligibility. All snapshots carry a link to check the current listing through the existing item-detail flow. Current availability must still be checked.

## Generation and notification delivery

`generate_report` only constructs and persists a report. Owner-requested generation may occur before 08:00 Eastern. `queue_daily_report`, called by the existing hosted scan, refreshes due content and claims one daily dispatch per Eastern date. A preview or opening a view cannot consume the scheduled daily notification. Normal daily pushes are still sent when no opportunities exist.

Daily notifications use the same human headline and practical executive conclusion, with a concise partial-review disclosure. `/?report=<id>` opens Summary and scrolls directly to Intelligence.

Discovery notifications require explicit notable/urgent significance, sufficient confidence and a meaningful reason. Developing evidence must represent a material change. Routine recurrence, low-confidence claims and unverified upside stay in the journal. A per-finding 24-hour cooldown prevents repeated alerts, with one high-confidence urgent escalation allowed. Up to three qualifying discoveries are queued per review, ordered by priority. Durable keys include finding identity/revision/priority; destinations are inserted transactionally. Urgent items lead dispatch and use the existing Web Push urgency header. Provider urgency is not a promise to bypass device settings.

Idempotent research publication recovers the notification queue after an interrupted post-completion response. Replaying saved output cannot duplicate a finding revision or notice. Daily change selection retains the strongest significant event since the previous report even if a later batch supplies only a routine recurrence.

## Production validation

- [December 11 report](https://notifierr.notifierr.workers.dev/?report=eaf7d1e939784af8ac1a55e67fb5882d): original technical research preserved, concise legacy projection and old sparse opportunities verified.
- [December 12 report](https://notifierr.notifierr.workers.dev/?report=12e3be3e429c4e4ca562b2ca0c843284): native short briefing, two meaningful recent developments, up to three modeled available listings and complete technical output verified.
- New report notification accepted at **00:06:16 ET on December 12**. The owner confirmed **closed-app phone display and the Summary landing view**. Discovery deep-link selection was verified in the deployed mobile browser; those provider acceptances are not separately claimed as human-confirmed phone display.
- Real replay reviewed 240 records across two additional executions, including 80 distinct archived records. Zero unchanged evidence repeated. Existing finding keys and longitudinal evidence were reused.
- Both reports and all views were exercised against authenticated production data. Evidence/revision expansion, full supporting research retrieval and history navigation worked. No horizontal overflow at 320, 390 or 430 px. Mobile screenshots are under ignored `output/playwright/`.
- A temporary asset substitution was used for pre-deploy preview, then fully removed before hosted release verification. Existing main design, listing actions and unrelated workspace edits were preserved.

## Validation and remaining observations

Final full backend suite: **501 passed**, including the accelerated soak, with one existing Pydantic deprecation warning. The final focused intelligence suite: **28 passed**. Frontend tests/build, an independent build of the focused indexed frontend, critical Ruff checks and Python compilation passed. Database schema remains `20261211_0013`; this patch requires no production migration. A fresh isolated SQLite upgrade/downgrade/upgrade verifies migration compatibility separately.

The main [release checkpoint](autonomous-intelligence.md) records production run IDs, delivery receipts, deployment versions and the final verification commit. Report cards were also verified to expose zero mutation buttons and open the existing item-detail route correctly. Remaining observations are the actual next 08:00 dispatch and the full post-release 24-hour soak. Hosted health warnings remain active. AI still requires the Windows host/login available; Discord remains unconfigured, the historical backlog remains bounded/deferred, and no purchase/repair/resale outcomes verify modeled margins. The separate legacy desktop scanner was not stopped or migrated.
