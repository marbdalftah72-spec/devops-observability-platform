"""Platform facade: one API-like object wiring every subsystem together."""
from __future__ import annotations
from .alerts import AlertEngine, AlertRule, Silence
from .anomaly import AnomalyDetector
from .config import Config
from .dashboards import DashboardRegistry
from .health import HealthRegistry
from .incidents import IncidentManager
from .logs import LogStore
from .metrics import MetricsStore
from .models import LogRecord, MetricSample, Span
from .notifications import MemoryChannel, NotificationRouter
from .query import evaluate_query
from .reporting import build_report, to_json, to_markdown, to_text
from .retention import RetentionPolicy
from .slo import SLO, SLOEngine
from .traces import TraceStore
from .utils import now_ts
class ObservabilityPlatform:
    """API-like interface. All methods return plain dicts / model objects."""
    def __init__(self,config:Config|None=None):
        self.config=config or Config()
        self.metrics=MetricsStore(self.config.max_samples_per_series)
        self.logs=LogStore(self.config.max_logs)
        self.traces=TraceStore()
        self.alerts=AlertEngine(self.metrics)
        self.slos=SLOEngine()
        self.health=HealthRegistry()
        self.incidents=IncidentManager()
        self.notifications=NotificationRouter()
        self.notifications.add_channel(MemoryChannel("default"))
        self.dashboards=DashboardRegistry.default()
        self.anomaly=AnomalyDetector(self.metrics,self.config.anomaly_z_threshold)
        self.retention=RetentionPolicy(metrics_seconds=self.config.retention_seconds,
                                       logs_seconds=self.config.retention_seconds)
    # ingestion
    def ingest_metric(self,name,value,timestamp=None,labels=None,kind="gauge"):
        return self.metrics.ingest(MetricSample(name,value,now_ts() if timestamp is None else timestamp,labels or {},kind))
    def ingest_log(self,message,level="INFO",service="unknown",timestamp=None,labels=None,trace_id=""):
        return self.logs.ingest(LogRecord(message,level,now_ts() if timestamp is None else timestamp,service,labels or {},trace_id))
    def ingest_log_line(self,line,**kw): return self.logs.ingest_line(line,**kw)
    def start_span(self,*a,**kw): return self.traces.start_span(*a,**kw)
    def ingest_span(self,span:Span): return self.traces.ingest(span)
    # configuration of rules / objectives
    def add_alert_rule(self,**kw): return self.alerts.add_rule(AlertRule(**kw))
    def add_silence(self,rule,until,reason=""): return self.alerts.add_silence(Silence(rule,until,reason))
    def add_slo(self,**kw): return self.slos.add(SLO(**kw))
    def record_slo_event(self,name,good,ts=None): self.slos.record(name,good,now_ts() if ts is None else ts)
    # evaluation / querying
    def evaluate_alerts(self,ts=None,notify=True,open_incident=False):
        result=self.alerts.evaluate(ts)
        if notify:
            for a in result["fired"]:
                if a.state=="firing": self.notifications.notify_alert(a)
        if open_incident and result["fired"]:
            result["incident"]=self.incidents.from_alerts(result["fired"],ts=ts)
        return result
    def query(self,text,start=None,end=None): return evaluate_query(self.metrics,text,start,end)
    def search_logs(self,**kw): return self.logs.search(**kw)
    def scan_anomalies(self,metric,**kw): return self.anomaly.scan(metric,**kw)
    def dashboard(self,slug="service-overview",**kw): return self.dashboards.get(slug).render(self.metrics,**kw)
    def apply_retention(self,ts=None): return self.retention.apply(self,ts)
    # reporting / persistence
    def report(self,ts=None): return build_report(self,ts)
    def report_markdown(self,ts=None): return to_markdown(self.report(ts))
    def report_json(self,ts=None): return to_json(self.report(ts))
    def report_text(self,ts=None): return to_text(self.report(ts))
    def export_all(self):
        return {"config":self.config.to_dict(),"metrics":self.metrics.export(),
                "logs":self.logs.export(),"spans":self.traces.export(),
                "incidents":self.incidents.export()}
    def import_all(self,data):
        counts={}
        counts["metrics"]=len(self.metrics.import_samples(data.get("metrics",[])))
        counts["logs"]=len(self.logs.import_records(data.get("logs",[])))
        counts["spans"]=len(self.traces.import_spans(data.get("spans",[])))
        return counts
    def status(self,ts=None):
        ts=now_ts() if ts is None else ts
        return {"metric_series":len(self.metrics.names()),"samples":self.metrics.count(),
                "logs":self.logs.stats()["total"],"traces":len(self.traces.trace_ids()),
                "active_alerts":len(self.alerts.active_alerts()),
                "open_incidents":len(self.incidents.open_incidents()),
                "slos":[s["name"] for s in self.slos.all_status(ts)]}
def demo_platform(seed_ts=1_700_000_000.0):
    """Deterministic demo data used by the CLI demo and examples."""
    p=ObservabilityPlatform()
    for i in range(60):
        ts=seed_ts+i*60
        p.ingest_metric("cpu_usage",40+ (i%10)*3,ts,{"host":"web-1"})
        p.ingest_metric("memory_usage",55+(i%7)*2,ts,{"host":"web-1"})
        p.ingest_metric("http_requests_total",i*120,ts,{"service":"api"},kind="counter")
        p.ingest_metric("http_latency_seconds",0.05+(i%5)*0.02,ts,{"service":"api"},kind="histogram")
        p.ingest_log("request handled","INFO","api",ts)
        if i%17==0: p.ingest_log("upstream timeout","ERROR","api",ts)
    p.add_alert_rule(name="HighCPU",metric="cpu_usage",operator=">",threshold=60,severity="warning",window=3600)
    p.add_slo(name="api-availability",service="api",target=0.99)
    p.slos.record_counts("api-availability",good=995,bad=5,ts=seed_ts+3600)
    span=p.start_span("GET /items",service="api",start=seed_ts)
    child=p.start_span("db.query",service="db",trace_id=span.trace_id,parent_id=span.span_id,start=seed_ts+0.01)
    child.finish(seed_ts+0.08); span.finish(seed_ts+0.12)
    p.health.register("api-up",lambda: True,service="api")
    p.health.register("db-up",lambda: {"status":"up","detail":"ok"},service="db")
    return p
