"""Runnable example: ingest signals, alert, report. Run from repo root:
    PYTHONPATH=src python3 examples/example_usage.py
"""
from devops_observability import demo_platform

def main():
    p = demo_platform()
    result = p.evaluate_alerts(ts=1_700_000_000 + 3600, open_incident=True)
    print("fired:", [a.rule for a in result["fired"]])
    print("query:", p.query("p95(http_latency_seconds)"))
    print("anomalies:", p.scan_anomalies("cpu_usage")["points"], "points scanned")
    print("dashboard:", p.dashboard()["title"])
    print()
    print(p.report_markdown(ts=1_700_000_000 + 3600))

if __name__ == "__main__":
    main()
