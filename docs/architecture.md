# Architecture

## Signal flow

```
producers ──► ingest_metric / ingest_log / start_span ──► stores
                                                              │
        ┌──────────────┬──────────────┬──────────────┐       │
        ▼              ▼              ▼              ▼       ▼
   AlertEngine     SLOEngine   AnomalyDetector  Dashboards  Reports
        │                                              
        ▼                                              
 NotificationRouter ──► channels        IncidentManager (correlation)
```

## Layers

1. **Models + validation** (`models.py`, `validation.py`) — every record is
   validated at construction; stores never see malformed data.
2. **Stores** (`metrics.py`, `logs.py`, `traces.py`) — in-memory, capped,
   prunable, exportable. Time is always epoch seconds passed in by callers,
   never read implicitly inside query paths, which keeps evaluation
   deterministic and replayable.
3. **Engines** (`alerts.py`, `slo.py`, `anomaly.py`, `health.py`,
   `incidents.py`) — pure computations over store contents.
4. **Presentation** (`dashboards.py`, `reporting.py`, `query.py`) — turn
   store contents into data, text, Markdown or JSON.
5. **Interfaces** (`platform.py`, `cli.py`, `server.py`) — the facade wires
   everything; CLI and HTTP are thin adapters over it.
6. **Persistence** (`store.py`, `retention.py`) — SQLite tables for samples,
   logs and spans; atomic JSON snapshots for whole-platform state.

## Key decisions

- **Stdlib only.** `dataclasses`, `sqlite3`, `wsgiref`, `argparse`,
  `statistics`, `hashlib`. Zero install friction, fully auditable.
- **Explicit evaluation.** Alerts evaluate when `evaluate_alerts(ts)` is
  called, not on a hidden background thread — callers control cadence and
  tests control time.
- **Fingerprint deduplication.** An alert's identity is a hash of rule +
  metric + labels, so repeated evaluations update one alert instead of
  spamming notifications.
- **Counters handle resets.** `rate()` treats a decreasing counter as a
  process restart and counts from zero, matching exporter behaviour.
