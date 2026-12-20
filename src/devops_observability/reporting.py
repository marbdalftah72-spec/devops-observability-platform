"""Reporting: Markdown, JSON and plain-text operational reports."""
from __future__ import annotations
import json
from .utils import iso, human_duration
def build_report(platform,ts=None):
    from .utils import now_ts
    ts=now_ts() if ts is None else ts
    return {"generated_at":iso(ts),"timestamp":ts,
            "metrics":platform.metrics.summary(),
            "logs":platform.logs.stats(),
            "alerts":platform.alerts.summary(),
            "active_alerts":[a.to_dict() for a in platform.alerts.active_alerts()],
            "slos":platform.slos.all_status(ts),
            "incidents":platform.incidents.stats(),
            "traces":{"count":len(platform.traces.trace_ids()),
                      "error_traces":platform.traces.error_traces(),
                      "services":platform.traces.service_stats()},
            "health":platform.health.report() if platform.health._checks else {"overall":"unknown","services":{},"checks":{}}}
def to_json(report,indent=2): return json.dumps(report,indent=indent,sort_keys=True,default=str)
def to_markdown(report):
    lines=[f"# Observability Report",f"Generated: {report['generated_at']}","",
           f"Health: **{report['health']['overall']}**","",
           "## Metrics","| Metric | Count | Avg | Min | Max | p95 |","|---|---:|---:|---:|---:|---:|"]
    for name,s in sorted(report["metrics"].items()):
        lines.append(f"| {name} | {s['count']} | {s['avg']:.4g} | {s['min']:.4g} | {s['max']:.4g} | {s['p95']:.4g} |")
    lines += ["","## Logs",f"Total: {report['logs']['total']}  Error rate: {report['logs']['error_rate']:.2%}","",
              "## Alerts",f"Active: {report['alerts']['active']} of {report['alerts']['rules']} rules"]
    for a in report["active_alerts"]: lines.append(f"- [{a['severity']}] {a['rule']}: {a['message']}")
    lines += ["","## SLOs","| SLO | Target | Attainment | Budget left | Burn 1h |","|---|---:|---:|---:|---:|"]
    for s in report["slos"]:
        lines.append(f"| {s['name']} | {s['target']:.3%} | {s['attainment']:.3%} | {s['budget_remaining']:.1%} | {s['burn_rate_1h']:.2f}x |")
    inc=report["incidents"]
    lines += ["","## Incidents",f"Total: {inc['total']}  Open: {inc['open']}  Resolved: {inc['resolved']}",
              f"MTTR: {human_duration(inc['mttr_seconds']) if inc['mttr_seconds'] is not None else 'n/a'}","",
              "## Traces",f"Traces: {report['traces']['count']}  Error traces: {len(report['traces']['error_traces'])}"]
    return "\n".join(lines)+"\n"
def to_text(report):
    return (f"Health={report['health']['overall']} metrics={len(report['metrics'])} "
            f"logs={report['logs']['total']} active_alerts={report['alerts']['active']} "
            f"open_incidents={report['incidents']['open']} traces={report['traces']['count']}")
