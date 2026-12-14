# Mobile, desktop and performance audit — December 13, 2026

The focused release fixes the notification detail contrast, clarifies modeled finances, compacts navigation and removes repeated overview loading. Production scoring, pricing, search behavior, research execution and notification infrastructure are preserved. Existing unrelated frontend edits remain untouched in D:/PythonProjects/Notifierr; release source is the clean codex/mobile-performance-audit worktree.

## Measured production results

Measurements use the signed-in owner browser at 390 × 844, after all preview routes were removed. Two baseline cold loads and four post-release cold loads were captured. A separate warm load explicitly returned cache_hit=true.

| Measure | Before | After |
| --- | --- | --- |
| First opportunity rendered | 4.97–4.99 s | 1.73–5.47 s |
| Median first-card render | 4.98 s | 2.88 s |
| Initial API network settle | 9.88–9.92 s | 2.24–6.00 s |
| Initial API request count | 6 | 4 |
| Decoded initial API JSON | about 106 KB | about 20 KB |
| Warm first-card render | not separately established | 0.26 s |
| Visible polling intervals | scanner 45 s; intelligence 60 s | unchanged; overlap and visibility guards verified |

These are live observations, not an identical-data experiment: the hot source changed from 538 to 541–542 records and available cards from eight to six. Bytes are decoded JSON, not compressed wire size. First-card time records DOM insertion from navigation start; network settle includes the browser's 500 ms idle window. The counts-container timestamp is not used as proof of fresh counts. The final cold sample reached 5.47 seconds, slower than the baseline first-card samples. Typical response improved in this small sample, but cold latency remains variable; no guaranteed speedup is claimed. Server/database/CPU contributions to the remaining variance were not isolated with production traces.

On an isolated, fixed **538-row synthetic SQLite fixture**, the three old dashboard data paths executed **693 SQL statements** in total (counts 33, preview 123, stats 537). The new initial overview executed **33**; on-demand stats fell to **55**. These include transactions and default-initialization writes. They are local statement counts, not measured production PostgreSQL counts or latency. Existing business helpers were exercised; eBay was disabled. Full-list pagination remains server filtered and bounded: two real 50-item pages returned HTTP 200, 541 total matches, no overlap, and about 2.00/1.90 seconds in this observation.

## Root causes and focused fixes

- The detail card referenced undefined panel/muted aliases, falling back to white while inheriting near-white text. A later global mint background also overrode the dark profit style. Shared surface/text/financial tokens now govern these views; the existing dark palette is preserved. Small secondary-text tokens were made more readable. There is no existing light-mode switch; browser light preference retains the supported dark design.
- The old detail page could promote profit_high into its headline when expected profit was unavailable. Cards, report listings and direct details now share financial selectors/components. Unknown stays unknown, zero stays zero, and the canonical server cash estimate takes precedence. Modeled upside, risk reserve, repair uncertainty, preferred scoring thresholds and actual alert criteria remain explicit. Legacy scoring notes name their reserve-adjusted basis. No scoring rule or numeric threshold changed.
- Counts, preview and eager statistics independently evaluated much of the same hot dataset. The new overview returns coherent counts and at most 24 compact cards (12 requested by the UI) from one bounded evaluation. It reuses the existing 15-second user-scoped counts cache. HTTP read coalescing has no role in scan ownership; database scan leases are unchanged.
- Statistics performed one correction query per listing. The same existing decorator now batches those lookups. Statistics load only when their existing disclosure is opened. Full-list requests use compact card projections with the existing server search, ranking, filtering and pagination.
- Intelligence health unnecessarily selected completed analysis bodies. It now selects health columns only; collapsed health has a compact response. Summary, Discoveries, History and Technical fetch their own data. The human report is a deterministic projection of the stored structured report; the complete report and supporting research remain available on demand. No extra AI summary execution occurs.
- Latest-request guards and cancellation prevent old search results from replacing newer results. Unchanged expanded evidence survives refresh; changed revisions reload lazily. Poll requests do not overlap, existing content remains during refresh, and the direct detail route does not poll dashboard health.

## Responsive and phone validation

Dashboard, Settings, Admin and all four intelligence views passed **42** hosted layout checks at 320/390/430/768/1280/1440 px without page overflow; direct opportunity details passed six more. Settings/Admin were tested through their existing modal close controls. Research revision history and the complete supporting run loaded correctly; no supporting-run request occurred before the explicit button click.

At 390 px the dashboard header fell from about **181 to 113 px**, and the first opportunity moved from **506 to 388 px**. At tablet width its first card moved from 478 to 369 px. Desktop uses two shared-card columns, with expanded cards spanning both columns; no separate desktop implementation was introduced. Individual card heights can grow with longer titles and clearer notes; no blanket card-height reduction is claimed.

The phone detail image fell from **360 to 100 px** (160 px desktop), and its title/figures now appear near the top. For the measured example, title contrast improved from **1.07:1 to 17.60:1**, and the profit figure from **1.47:1 to 8.45:1**, using computed solid/alpha-composited backgrounds. These are representative measurements, not a claim that every decorative/disabled element passes a complete accessibility certification.

The owner confirmed the installed iPhone app opens an existing opportunity notification into a **readable dark detail page**, and confirmed receipt of the **December 13 morning intelligence notification**. Browser checks cover direct item/report/discovery links. The real December 11 report also opened through its Summary deep link: the compact response was 2,519 bytes versus 21,064 bytes for the preserved full report. Automated browser coverage is Chromium; the native iPhone confirmation covers the reported detail failure, not every Safari form or a native performance benchmark.

Controlled browser regressions passed for overlapping polls, hidden-state suppression, aborted older searches and watch feedback. All action writes were intercepted in an isolated page; owner listing states were not changed. Real server search/sort and bounded pagination were separately exercised. A 139.7-second visible observation recorded status requests at 45-second spacing and intelligence requests at 60-second spacing. This audit browser kept visibilityState=visible when another tab opened, so natural hidden-tab suspension is not claimed; controlled hidden-state coverage is recorded separately.

## Reliability checkpoint

The corrected natural six-hour review started **December 12 at 17:29:32 ET** and completed **17:30:58 ET**. A later catch-up completed **December 13 at 20:10:42 ET**. Independent hosted monitoring provider-dispatched a missing-host warning at **22:31:10 ET December 12**, and stale-AI warning at **01:32:29 ET December 13**. Those records prove dispatch, not phone display. Today's daily push was accepted **08:02:21 ET** and the owner confirmed receipt.

The first real soak is **attention_required**, not a clean pass: 147 background invocations spanning 24.34 hours, 17 failed/skipped eBay 429/cooldown outcomes, maximum start gap about 621 seconds, and only two distinct successful scheduled AI periods instead of four. Recovery and later catch-up preserve those gaps. No manual AI execution, simulated elapsed-time proof, scan pause or scoring modification was introduced by this audit. Final readiness was successful around 21:18 ET; scanner state was running with zero consecutive failures and last background success at 21:11 ET. AI health was current and Windows contact recorded at 21:16 ET.

## Validation, evidence and remaining limits

Full backend suite: **547 passed**, including accelerated scheduler soak; one pre-existing Pydantic deprecation warning. Final projection changes passed focused backend checks. Frontend tests/build passed, including unknown/zero/canonical estimates, reserve-basis explanations, preserved expanded evidence and stale-detail rejection. Fresh isolated SQLite upgrade → full downgrade → upgrade passed; production schema remains **20261211_0013**.

[Structured measurements](mobile-performance-evidence-2026-12-13.json) retain timings, payload sizes, SQL-count scope, viewport checks and browser regressions. Raw logs/screenshots remain under ignored audit/intelligence and output/playwright in the original workspace. The original manual frontend edits were not staged or overwritten.

The hot dashboard still evaluates up to 1,500 persisted lightweight rows with existing Python eligibility logic; archived browsing has its existing 2,500-row cap and disclosed source_truncated field. Counts are not an unbounded marketplace census. No production EXPLAIN plan or exact production database statement count is available through the scoped HTTP audit; no speculative index was added. Full-list requests still evaluate their bounded source and may remain slower than a warm overview. Future optimization should use measured query plans and preserve business-rule parity.

Rollback through the existing main-branch deployment pipeline to 2ceaa2a if needed. No schema rollback is required. Keep the live scan/retention schedules, Codex task, host pulse, notification subscriptions and saved research history.
