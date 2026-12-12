import { useEffect, useState } from "react";
import { getIntelligenceStatus, getIntelligenceReports, getIntelligenceReport, getIntelligenceFindings } from "../api.js";

const timeLabel = (value) => value ? new Date(value).toLocaleString() : "No successful review yet";
function listingLink(id) {
  const match = /^v1\|(\d+)\|/.exec(id || "");
  return match ? `https://www.ebay.com/itm/${match[1]}` : null;
}

export default function IntelligencePanel() {
  const params = new URLSearchParams(window.location.search);
  const [open, setOpen] = useState(params.has("report") || params.has("intelligence"));
  const [status, setStatus] = useState(null);
  const [reports, setReports] = useState([]);
  const [findings, setFindings] = useState([]);
  const [error, setError] = useState("");
  useEffect(() => {
    let cancelled = false;
    async function refresh() {
      if (document.hidden || !navigator.onLine) return;
      try {
        const health = await getIntelligenceStatus();
        if (cancelled) return;
        setStatus(health);
        if (open) {
          const [reportData, findingData] = await Promise.all([getIntelligenceReports(), getIntelligenceFindings()]);
          if (cancelled) return;
          const reportId = params.get("report") || reportData.reports?.[0]?.id;
          const detail = reportId ? await getIntelligenceReport(reportId) : null;
          if (cancelled) return;
          setReports(detail ? [detail, ...(reportData.reports || []).filter((r) => r.id !== detail.id)] : (reportData.reports || []));
          setFindings(findingData.findings || []);
        }
        setError("");
      } catch (reason) { if (!cancelled) setError(reason.message); }
    }
    refresh();
    const timer = window.setInterval(refresh, 60000);
    document.addEventListener("visibilitychange", refresh);
    window.addEventListener("online", refresh);
    return () => { cancelled = true; window.clearInterval(timer); document.removeEventListener("visibilitychange", refresh); window.removeEventListener("online", refresh); };
  }, [open]);
  const selected = reports.find((r) => r.id === params.get("report")) || reports[0];
  const report = selected?.content;
  const warning = status?.push_reenrollment_required;
  return <details className="panel" open={open} onToggle={(event) => setOpen(event.currentTarget.open)}>
    <summary>Intelligence · {status?.state || "Checking"} · Last review {timeLabel(status?.last_success_at)}</summary>
    {open ? <div className="panel-body">
      {error ? <p role="alert">Intelligence could not refresh: {error}</p> : null}
      {warning ? <p role="status">A device subscription expired. Check Settings → Phone and browser push; renew any device marked expired.</p> : null}
      {status?.stale ? <p role="alert">AI analysis is overdue. Current market conclusions may be incomplete.</p> : null}
      {status?.latest_run?.error ? <p role="alert">Latest review failed: {status.latest_run.error}</p> : null}
      {report ? <article>
        <h3>{selected.title}</h3>
        <p>Generated {timeLabel(report.generated_at)} · {report.incomplete ? "Incomplete analysis" : "Analysis available"}</p>
        <p style={{ whiteSpace: "pre-wrap" }}>{report.conclusion}</p>
        <h4>Alert investigation</h4><p>{report.alert_investigation}</p>
        <h4>Search effectiveness</h4><p>{report.search_assessment}</p>
        <p>Analysis completed {timeLabel(report.analysis_completed_at)}. Evidence selection: {report.coverage?.selected_records ?? "unknown"}; deferred records: {report.coverage?.deferred_records ?? "unknown"}.</p>
        <p>{report.operations?.background_cycles} background cycles · {report.operations?.new_listings} new listings · {report.operations?.alerts_sent} scan alerts sent. Scoring statistics include rescoring.</p>
        {report.opportunities?.length ? <><h4>Available opportunities · modeled estimates</h4><ul>{report.opportunities.map((item) => <li key={item.item_id}><a href={listingLink(item.item_id) || "/"} target="_blank" rel="noreferrer">{item.title}</a> · estimated profit ${item.estimated_profit ?? "unknown"}. {item.manual_review_reason}</li>)}</ul></> : <p>No qualifying available opportunities in this report's bounded listing sample.</p>}
        {report.proposed_improvements?.length ? <><h4>Proposals for review</h4><ul>{report.proposed_improvements.map((text, index) => <li key={index}>{text}</li>)}</ul></> : null}
        {report.limitations?.length ? <><h4>Data limits and unsuccessful hypotheses</h4><ul>{report.limitations.map((text, index) => <li key={index}>{text}</li>)}</ul></> : null}
      </article> : <p>No daily intelligence report has been published yet.</p>}
      <h3>Research history</h3>
      {findings.length ? findings.map((entry) => <article key={entry.id} className="settings-section">
        <h4>{entry.title}</h4><p>{entry.status.replaceAll("_", " ")} · {entry.confidence} confidence · revision {entry.revision}</p>
        <p>{entry.finding.evidence}</p><p>{entry.finding.recommendation}</p>
        <p>Proposed regression: {entry.finding.regression_test}</p>
        <p>{entry.finding.listing_ids.map((id) => <span key={id}>{listingLink(id) ? <a href={listingLink(id)} target="_blank" rel="noreferrer">{id}</a> : id}{" "}</span>)}</p>
      </article>) : <p>No structured findings have been published.</p>}
      {reports.length > 1 ? <><h4>Previous daily reports</h4><ul>{reports.slice(1).map((r) => <li key={r.id}><a href={`/?report=${encodeURIComponent(r.id)}`}>{r.title}</a></li>)}</ul></> : null}
    </div> : null}
  </details>;
}
