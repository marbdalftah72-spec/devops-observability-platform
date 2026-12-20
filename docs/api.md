# API reference

## Python facade — `ObservabilityPlatform`

| Method | Purpose |
|---|---|
| `ingest_metric(name, value, timestamp=None, labels=None, kind="gauge")` | add a sample |
| `ingest_log(message, level, service, ...)` / `ingest_log_line(line)` | add a log |
| `start_span(name, service, trace_id=None, parent_id="")` | begin a span |
| `add_alert_rule(name=, metric=, operator=, threshold=, severity=, agg=, window=, for_seconds=)` | register a rule |
| `add_silence(rule, until, reason="")` | silence a rule until a timestamp |
| `evaluate_alerts(ts=None, notify=True, open_incident=False)` | run evaluation |
| `add_slo(name=, service=, target=)` / `record_slo_event(name, good, ts)` | SLO tracking |
| `query(text, start=None, end=None)` | query language (below) |
| `search_logs(text=, level=, service=, trace_id=)` | log search |
| `scan_anomalies(metric)` | z-score / EWMA / spike / flatline scan |
| `dashboard(slug="service-overview")` | rendered dashboard data |
| `report()` / `report_markdown()` / `report_json()` / `report_text()` | reports |
| `export_all()` / `import_all(data)` | snapshot round-trip |
| `apply_retention(ts=None)` | prune old data per policy |
| `status()` | counters summary |

## Query language

```
avg(cpu_usage)                      aggregators: avg mean min max sum count
p95(http_latency_seconds)           last median stddev p50 p90 p95 p99 rate
rate(http_requests_total)
avg(cpu_usage{host="web-1"}) > 80   label matchers + comparison
cpu_usage                           bare metric = last value
```

Comparisons: `> >= < <= == !=`. Result: `{agg, metric, labels, value,
operator, threshold, matches?}`.

## HTTP API (WSGI, `server.make_app` / `obs serve`)

| Route | Description |
|---|---|
| `GET /health` | status + counters |
| `GET /api/status` | platform counters |
| `GET /api/metrics` | per-metric summaries |
| `GET /api/alerts` | active alerts |
| `GET /api/query?q=avg(cpu_usage)` | evaluate a query |
| `GET /api/logs?text=&level=&service=` | search logs |
| `GET /api/report?format=json\|markdown\|text` | full report |
| `POST /api/metrics` | ingest `{"name","value","labels"?,"kind"?}` |
| `POST /api/logs` | ingest `{"message","level"?,"service"?}` |
| `POST /api/evaluate` | evaluate alert rules |

Errors return `400` with `{"error": "..."}`; unknown routes return `404`.

## CLI

```
obs demo
obs report [--format markdown|json|text] [--snapshot FILE]
obs query 'avg(cpu_usage) > 60'
obs snapshot FILE
obs ingest-metric NAME VALUE --snapshot FILE [--label k=v ...]
obs status
obs serve [--host H] [--port P]
```
