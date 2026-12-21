# DevOps Observability Platform

A runnable observability toolkit in **pure Python standard library** —
no third-party dependencies. It unifies the four signals every operations
team watches (metrics, logs, traces, health) with alerting, SLOs, anomaly
detection, dashboards, incidents, notifications, reporting and persistence.

## Features

- **Metrics** — labelled time series (gauge / counter / histogram), windowed
  aggregation (`avg`, `min`, `max`, `sum`, `count`, `last`, `median`,
  `stddev`, `p50/p90/p95/p99`), counter `rate()` with reset handling,
  downsampling into buckets, per-series caps and pruning.
- **Logs** — structured records, plain-text and JSON line parsing, full-text /
  level / service / trace-id search, error-rate and top-message statistics.
- **Traces** — spans with parent/child trees, trace duration, slowest-span
  ranking, per-service latency percentiles and error counts.
- **Alerting** — threshold rules over any aggregator with label matchers,
  `for_seconds` pending periods, deduplication by fingerprint, silences,
  automatic resolution, severity routing to notification channels with
  throttling.
- **SLOs** — attainment, error-budget remaining, 1h/6h burn rate, breach
  detection.
- **Anomaly detection** — z-score, EWMA residuals, spike ratios, flatlines.
- **Query language** — `avg(cpu_usage{host="web-1"}) > 80`,
  `rate(http_requests_total)`, `p95(http_latency_seconds)`.
- **Health checks** — registry with criticality, exception capture,
  dependency degradation propagation.
- **Incidents** — lifecycle (open → acknowledged → mitigated → resolved),
  alert correlation, MTTR.
- **Dashboards** — panels bound to queries, rendered as data or text;
  a default "Service Overview" dashboard ships built in.
- **Reporting** — Markdown, JSON and one-line text operational reports.
- **Persistence** — JSON snapshots (atomic write) and SQLite storage.
- **Retention** — per-signal retention windows applied in one call.
- **Interfaces** — an API-like Python facade (`ObservabilityPlatform`), a
  CLI (`obs`), and a WSGI HTTP JSON API (stdlib `wsgiref`).

## Quick start

```bash
cd devops-observability-platform
PYTHONPATH=src python3 -m devops_observability demo
PYTHONPATH=src python3 -m devops_observability query 'avg(cpu_usage)'
PYTHONPATH=src python3 -m devops_observability report --format json
PYTHONPATH=src python3 -m devops_observability serve --port 8765
```

```python
from devops_observability import ObservabilityPlatform

p = ObservabilityPlatform()
p.ingest_metric("cpu_usage", 72.5, labels={"host": "web-1"})
p.ingest_log("request handled", level="INFO", service="api")
p.add_alert_rule(name="HighCPU", metric="cpu_usage", operator=">",
                 threshold=60, severity="warning", window=300)
p.add_slo(name="api-availability", service="api", target=0.99)
print(p.evaluate_alerts())
print(p.query("avg(cpu_usage) > 60"))
print(p.report_markdown())
```

HTTP API:

```bash
curl localhost:8765/health
curl 'localhost:8765/api/query?q=p95(http_latency_seconds)'
curl -X POST localhost:8765/api/metrics -d '{"name":"queue_depth","value":7}'
curl 'localhost:8765/api/report?format=markdown'
```

## Project layout

```
src/devops_observability/
  models.py         MetricSample, LogRecord, Span, Alert, Incident
  validation.py     field validation with precise errors
  config.py         JSON / dict / environment configuration
  metrics.py        time-series store + aggregation
  logs.py           log store + line parsing
  traces.py         span store + trace trees
  alerts.py         rules, silences, evaluation engine
  slo.py            objectives, error budgets, burn rate
  anomaly.py        z-score / EWMA / spike / flatline detection
  query.py          query language parser + evaluator
  health.py         health-check registry + dependencies
  incidents.py      incident lifecycle + MTTR
  notifications.py  channels, severity routing, throttling
  dashboards.py     panels + dashboard registry
  reporting.py      Markdown / JSON / text reports
  retention.py      retention policy enforcement
  store.py          SQLite + JSON snapshot persistence
  platform.py       ObservabilityPlatform facade + demo data
  server.py         WSGI HTTP JSON API
  cli.py            command-line interface
tests/              unittest suite (see below)
docs/               architecture, API reference, operations guide
examples/           runnable example script
```

## Tests

```bash
python3 -m unittest discover -s . -t . -v
```

## Design notes

- Everything is in-memory by default for speed and testability; snapshots and
  SQLite provide durability. Timestamps are epoch seconds (floats) everywhere,
  which makes deterministic tests and replay trivial.
- Validation happens at the model boundary: invalid names, non-finite values,
  unknown severities and bad label sets are rejected with field-level errors
  before they can pollute a store.
- Alert evaluation is pull-based and explicit (`evaluate_alerts(ts)`), so the
  same code runs in a cron loop, a request handler, or a unit test.

## Author

Ammar Abdel Fattah (عمار عبد الفتاح) — AI Engineer

## License

MIT — see [LICENSE](LICENSE).


---

## 🖼️ Project Snapshot

![DevOps Observability cover](https://capsule-render.vercel.app/api?type=waving&color=0:0f2027,50:203a43,100:2c5364&height=160&section=header&text=DevOps%20Observability&fontSize=38&fontColor=ffffff&animation=fadeIn)

![DevOps Observability repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=devops-observability-platform&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)
