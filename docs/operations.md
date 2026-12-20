# Operations guide

## Running

```bash
PYTHONPATH=src python3 -m devops_observability serve --host 0.0.0.0 --port 8765
```

Put a reverse proxy in front for TLS and authentication; the built-in server
is a reference implementation for embedding and local use.

## Evaluation cadence

Call `evaluate_alerts()` (or `POST /api/evaluate`) on your scrape interval,
e.g. every 15–60 seconds from cron or a scheduler loop:

```python
import time
while True:
    platform.evaluate_alerts(open_incident=True)
    platform.apply_retention()
    time.sleep(platform.config.evaluation_interval)
```

## Configuration

`Config` fields (JSON file, dict, or `OBS_<FIELD>` environment variables):
`retention_seconds`, `max_samples_per_series`, `max_logs`,
`evaluation_interval`, `default_slo_target`, `anomaly_z_threshold`,
`services`. Unknown keys are rejected.

## Capacity behaviour

- Each series keeps at most `max_samples_per_series` points (oldest dropped).
- Logs keep at most `max_logs` records.
- `apply_retention()` prunes metrics/logs older than `retention_seconds`
  and spans older than the trace retention window.
- For long-term storage, `retention.compact_series()` downsamples a metric
  into hourly buckets before archiving, and `store.SQLiteStore` persists
  samples, logs and spans to a file database.

## Alert hygiene

- Use `for_seconds` to avoid paging on single-sample spikes.
- Silence known maintenance with `add_silence(rule, until)`.
- Route severities separately: `notifications.route("critical", "pager")`,
  and set a throttle window to collapse repeat notifications.

## SLO practice

Record good/bad events at the request edge. Watch `burn_rate_1h`: above 1x
the budget is being spent faster than allowed; above 2x for an hour is a
common page threshold. `budget_remaining` going negative means the objective
is already breached for the window.
