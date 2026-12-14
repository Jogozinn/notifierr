import { useEffect, useRef, useState } from "react";
import { getIntelligenceStatus, getIntelligenceReports, getIntelligenceReport, getIntelligenceFindings, getIntelligenceFinding, getIntelligenceFindingHistory, getIntelligenceDevelopments, getIntelligenceResearch } from "../api.js";
import { INTELLIGENCE_VIEWS, intelligenceRoute, intelligenceLink, reportBriefing, discoveryBrief, reportOpportunities, listingLink } from "../intelligencePresentation.js";
import ItemTable from "./ItemTable.jsx";
import "../intelligence.css";

const timeLabel = value => value ? new Date(value).toLocaleString() : "Not available";
const words = value => String(value || "").replaceAll("_", " ");

export default function IntelligencePanel() {
  const [route, setRoute] = useState(() => intelligenceRoute(window.location.search));
  const [open, setOpen] = useState(route.open);
  const [status, setStatus] = useState(null);
  const [reports, setReports] = useState([]);
  const [selected, setSelected] = useState(null);
  const [findings, setFindings] = useState([]);
  const [developments, setDevelopments] = useState([]);
  const [error, setError] = useState("");
  const [reportError, setReportError] = useState("");
  const tabRefs = useRef([]);
  const panelRef = useRef(null);

  useEffect(() => {
    const update = () => { const next = intelligenceRoute(window.location.search); setRoute(next); if (next.open) setOpen(true); };
    window.addEventListener("popstate", update);
    return () => window.removeEventListener("popstate", update);
  }, []);
  useEffect(() => {
    let cancelled = false;
    let refreshing = false;
    async function refresh() {
      if (refreshing || document.hidden || !navigator.onLine) return;
      refreshing = true;
      try {
        const requests = [getIntelligenceStatus({compact: !open || route.view !== "Technical"}).then(health => { if (!cancelled) setStatus(health); })];
        if (open) {
          if (route.view !== "Discoveries") {
            requests.push(getIntelligenceReports().then(data => { if (!cancelled) setReports(data.reports || []); }));
          }
          if (route.view === "Discoveries") requests.push(getIntelligenceFindings().then(async data => {
            const journal = data.findings || [];
            if (route.discovery && !journal.some(f => f.id === route.discovery)) journal.unshift(await getIntelligenceFinding(route.discovery));
            if (!cancelled) setFindings(journal);
          }));
          if (route.view === "History") requests.push(getIntelligenceDevelopments().then(data => { if (!cancelled) setDevelopments(data.developments || []); }));
        }
        await Promise.all(requests);
        if (!cancelled) setError("");
      } catch (reason) { if (!cancelled) setError(reason.message); }
      finally { refreshing = false; }
    }
    refresh();
    const timer = window.setInterval(refresh, 60000);
    document.addEventListener("visibilitychange", refresh);
    window.addEventListener("online", refresh);
    return () => { cancelled = true; window.clearInterval(timer); document.removeEventListener("visibilitychange", refresh); window.removeEventListener("online", refresh); };
  }, [open, route.discovery, route.view]);
  const reportId = route.report || reports[0]?.id;
  const reportVersion = reports.find(r => r.id === reportId)?.updated_at;
  useEffect(() => {
    if (open && route.open && !route.discovery) panelRef.current?.scrollIntoView({ block: "start", behavior: "instant" });
  }, [open, route.view, route.report, route.discovery, selected?.id]);
  useEffect(() => {
    let cancelled = false;
    setReportError("");
    const presentation = route.view;
    if (!open || !reportId || !["Summary", "Technical"].includes(presentation)) return;
    setSelected(current => current?.id === reportId && current?._presentation === presentation ? current : null);
    getIntelligenceReport(reportId, {summary: presentation === "Summary"}).then(data => {
      if (!cancelled) setSelected({...data, _presentation: presentation});
    }).catch(reason => { if (!cancelled) setReportError(reason.message); });
    return () => { cancelled = true; };
  }, [open, reportId, reportVersion, route.view]);

  function navigate(next) {
    window.history.pushState({}, "", intelligenceLink(next));
    window.dispatchEvent(new PopStateEvent("popstate"));
  }
  function tabKey(event, index) {
    const keys = { ArrowRight: (index + 1) % 4, ArrowLeft: (index + 3) % 4, Home: 0, End: 3 };
    if (!(event.key in keys)) return;
    event.preventDefault();
    const next = keys[event.key];
    navigate({ report: route.report, view: INTELLIGENCE_VIEWS[next] });
    tabRefs.current[next]?.focus();
  }
  const report = selected?.content;
  return <details ref={panelRef} className="panel intelligence-panel" open={open} onToggle={event => setOpen(event.currentTarget.open)}>
    <summary>Daily intelligence <span className="intelligence-health">· {status?.state || "Checking"}</span></summary>
    {open ? <div className="panel-body">
      <div className="intelligence-tabs" role="tablist" aria-label="Intelligence views">
        {INTELLIGENCE_VIEWS.map((view, index) => <button key={view} ref={el => { tabRefs.current[index] = el; }} id={`intelligence-tab-${view}`} role="tab" aria-selected={route.view === view} aria-controls="intelligence-view" tabIndex={route.view === view ? 0 : -1} onKeyDown={event => tabKey(event, index)} onClick={() => navigate({ report: route.report, view })}>{view}</button>)}
      </div>
      {error ? <p role="alert">Intelligence could not refresh: {error}</p> : null}
      {status?.push_reenrollment_required ? <p className="intelligence-attention" role="alert">Phone notifications need renewal. Open Settings → Phone and browser push.</p> : null}
      {status?.stale ? <p className="intelligence-attention" role="status">Research is overdue. Current conclusions may be incomplete.</p> : null}
      {status?.latest_run?.error ? <p className="intelligence-attention" role="status">The latest research review failed. See Technical for execution details.</p> : null}
      <section id="intelligence-view" role="tabpanel" aria-labelledby={`intelligence-tab-${route.view}`} tabIndex={0}>
        {route.view === "Summary" ? report ? <Briefing report={report} selected={selected} navigate={navigate} /> : <p>{reportError || (reportId ? "Loading your briefing…" : "Your first daily briefing will appear here.")}</p> : null}
        {route.view === "Discoveries" ? <>
          <h3>Research journal</h3><p className="intelligence-muted">Practical findings and patterns, with their evidence and history.</p>
          {route.discovery && findings.length && !findings.some(f => f.id === route.discovery) ? <p role="status">This discovery is unavailable in the current journal page.</p> : null}
          {[...findings].sort((a, b) => Number(b.id === route.discovery) - Number(a.id === route.discovery)).map(entry => <Discovery key={entry.id} entry={entry} selected={route.discovery === entry.id} />)}
          {!findings.length ? <p>No findings have been published yet.</p> : null}
        </> : null}
        {route.view === "History" ? <>
          <h3>Daily briefings</h3><ul className="intelligence-history">{reports.map(r => <li key={r.id}><button onClick={() => navigate({ report: r.id })}>{r.report_day}</button><span>{r.title}</span></li>)}</ul>
          {!reports.length ? <p>No saved reports yet.</p> : null}
          <h3>Research developments</h3><ul className="intelligence-history">{developments.map(e => <li key={e.id}><span className="intelligence-muted">{timeLabel(e.created_at)} · {words(e.change)}</span><a href={intelligenceLink({ discovery: e.finding_id })} onClick={event => { event.preventDefault(); navigate({ discovery: e.finding_id }); }}>{e.title}</a></li>)}</ul>
        </> : null}
        {route.view === "Technical" ? <Technical key={selected?.id || "none"} report={report} status={status} reportError={reportError} /> : null}
      </section>
    </div> : null}
  </details>;
}

function Briefing({ report, selected, navigate }) {
  const brief = reportBriefing(report);
  const discoveries = (report.daily_discoveries || []).slice(0, 3);
  const opportunities = reportOpportunities(report);
  return <article className="intelligence-briefing">
    <p className="intelligence-eyebrow">Daily briefing · {selected.report_day} · About a minute</p>
    <h3>{brief.headline}</h3><p className="intelligence-lead">{brief.summary}</p>
    <dl className="intelligence-stats">
      <div><dt>Scan cycles</dt><dd>{report.operations?.background_cycles ?? "—"}</dd></div>
      <div><dt>New listings</dt><dd>{report.operations?.new_listings ?? "—"}</dd></div>
      <div><dt>Alert dispatches</dt><dd>{report.operations?.alerts_sent ?? "—"}</dd></div>
    </dl>
    <p className="intelligence-muted">Last 24 hours · Push devices: {report.notification_status?.active_push_devices ?? "unknown"}</p>
    {brief.attention?.length ? <section className="intelligence-attention"><h4>Needs your attention</h4><ul>{brief.attention.map((text, i) => <li key={i}>{text}</li>)}</ul></section> : null}
    <h4>Listings worth checking</h4>
    <p className="intelligence-muted">Report-time estimates. Verify availability and repairs; upside is speculative.</p>
    {opportunities.length ? <><ItemTable items={opportunities.slice(0, 1)} readOnly />{opportunities.length > 1 ? <details><summary>{opportunities.length - 1} more listings to check</summary><ItemTable items={opportunities.slice(1)} readOnly /></details> : null}</> : <p>No qualifying available listings were found in this report’s bounded sample.</p>}
    <h4>What changed</h4>
    {discoveries.length ? discoveries.map(f => {
      const briefFinding = discoveryBrief(f);
      return <article className="intelligence-discovery-brief" key={f.id || f.finding_key}><h5>{briefFinding.title}</h5><p>{briefFinding.impact}</p><details><summary>Action and evidence</summary><p>{briefFinding.action}</p><button onClick={() => navigate({ discovery: f.id })}>Open discovery</button></details></article>;
    }) : <p>{brief.legacy_excerpt ? "This earlier report has no change-only briefing. Its full findings are in Technical." : "No significant new or developing findings since the previous report."}</p>}
    {brief.market_observation ? <><h4>Market observation</h4><p>{brief.market_observation}</p></> : null}
    <p className="intelligence-uncertainty">{report.incomplete ? "Partial review. " : ""}{brief.uncertainty}</p>
    <button onClick={() => navigate({ report: selected.id, view: "Technical" })}>Full research and limitations</button>
    <p className="intelligence-muted">Updated {timeLabel(report.generated_at)}{brief.legacy_excerpt ? " · Shortened excerpt from the saved report" : ""}</p>
  </article>;
}

function Discovery({ entry, selected = false }) {
  const f = entry.finding || entry;
  const brief = discoveryBrief(f);
  const [history, setHistory] = useState(null);
  const [historyError, setHistoryError] = useState("");
  const heading = useRef(null);
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  useEffect(() => { if (selected) { heading.current?.focus({ preventScroll: true }); heading.current?.scrollIntoView({ block: "center", behavior: "instant" }); } }, [selected]);
  async function loadHistory(event) {
    if (!event.currentTarget.open || history || !entry.id) return;
    try { const data = await getIntelligenceFindingHistory(entry.id); if (alive.current) { setHistory(data.history || []); setHistoryError(""); } }
    catch (reason) { if (alive.current) setHistoryError(reason.message); }
  }
  return <article className={`intelligence-discovery${selected ? " intelligence-discovery-selected" : ""}`}>
    <h4 ref={heading} tabIndex={-1}>{brief.title}</h4>
    <p className="intelligence-muted">{words(entry.status)} · {entry.confidence} confidence · revision {entry.revision}</p>
    <p>{brief.impact}</p><p><strong>Recommended action:</strong> {brief.action}</p>
    <details onToggle={loadHistory}><summary>Evidence, revisions and proposals</summary>
      <p>{f.evidence}</p><p>{f.recommendation}</p>
      {f.counterexamples?.length ? <><h5>Counterexamples</h5><ul>{f.counterexamples.map((text, i) => <li key={i}>{text}</li>)}</ul></> : null}
      <h5>Proposed regression</h5><p>{f.regression_test}</p>
      <p className="intelligence-identifiers">{(f.listing_ids || []).map(id => <span key={id}>{listingLink(id) ? <a href={listingLink(id)} target="_blank" rel="noreferrer">{id}</a> : id}{" "}</span>)}</p>
      {historyError ? <p role="alert">History could not load: {historyError}. Close and reopen to retry.</p> : null}
      {history ? <><h5>Revision history</h5>{history.map((e, i) => <details key={e.run_id + ":" + i}><summary>{timeLabel(e.created_at)} · {words(e.change)}</summary><p>{e.finding.evidence}</p><p>{e.finding.recommendation}</p></details>)}</> : entry.id ? <p>Loading revision history…</p> : null}
    </details>
  </article>;
}

function Technical({ report, status, reportError }) {
  const [research, setResearch] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  const runId = report?.analysis_run_id || report?.ai_health?.latest_run?.id;
  async function loadResearch() {
    setLoading(true); setError("");
    try { const data = await getIntelligenceResearch(runId); if (alive.current) setResearch(data); }
    catch (reason) { if (alive.current) setError(reason.message); }
    finally { if (alive.current) setLoading(false); }
  }
  return <div className="intelligence-technical"><h3>Complete research</h3>
    {report ? <>
      <p>{report.conclusion}</p><h4>Alert investigation</h4><p>{report.alert_investigation}</p><h4>Search effectiveness</h4><p>{report.search_assessment}</p>
      <p>Analyzed {report.coverage?.selected_records ?? "unknown"} records · deferred {report.coverage?.deferred_records ?? "unknown"}. Completed {timeLabel(report.analysis_completed_at)}.</p>
      <h4>Data limitations and failed hypotheses</h4><ul>{(report.limitations || []).map((text, i) => <li key={i}>{text}</li>)}</ul>
      <h4>Proposed improvements</h4><ul>{(report.proposed_improvements || []).map((text, i) => <li key={i}>{text}</li>)}</ul>
      <h4>Findings saved with this report</h4>{(report.findings || []).map(f => <Discovery key={f.id || f.finding_key} entry={f} />)}
      {runId ? <><button onClick={loadResearch} disabled={loading}>{loading ? "Loading supporting research…" : research ? "Refresh supporting research" : "Load complete run and supporting evidence"}</button>{error ? <p role="alert">{error}</p> : null}{research ? <details open><summary>Research output, evidence and decision traces</summary><pre>{JSON.stringify(research, null, 2)}</pre></details> : null}</> : <p>This earlier report has no stored run reference.</p>}
      <details><summary>Complete saved report data</summary><pre>{JSON.stringify(report, null, 2)}</pre></details>
    </> : <p>{reportError || "No report selected."}</p>}
    <details><summary>Execution and notification status</summary><pre>{JSON.stringify(status, null, 2)}</pre></details>
  </div>;
}
