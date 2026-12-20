"""DevOps Observability Platform — metrics, logs, traces, alerts, SLOs.

Pure Python standard library. Quick start::

    from devops_observability import ObservabilityPlatform
    p = ObservabilityPlatform()
    p.ingest_metric("cpu_usage", 72.5, labels={"host": "web-1"})
    print(p.query("avg(cpu_usage)"))
    print(p.report_markdown())
"""
from .alerts import AlertEngine, AlertRule, Silence
from .config import Config
from .models import Alert, Incident, LogRecord, MetricSample, Span
from .platform import ObservabilityPlatform, demo_platform
from .validation import ValidationError
__version__="1.0.0"
__all__=["Alert","AlertEngine","AlertRule","Config","Incident","LogRecord","MetricSample",
         "ObservabilityPlatform","Silence","Span","ValidationError","demo_platform","__version__"]
