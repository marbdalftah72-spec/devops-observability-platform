import unittest
from tests import *  # noqa - ensures src on path
from devops_observability.metrics import MetricsStore
from devops_observability.models import MetricSample, LogRecord
from devops_observability.logs import LogStore, parse_line
from devops_observability.validation import ValidationError

class TestMetrics(unittest.TestCase):
    def setUp(self):
        self.m=MetricsStore()
        for i,v in enumerate([10,20,30,40]):
            self.m.ingest(MetricSample("cpu",v,timestamp=1000+i*60,labels={"host":"a"}))
        self.m.ingest(MetricSample("cpu",100,timestamp=1000,labels={"host":"b"}))
    def test_names(self): self.assertEqual(self.m.names(),["cpu"])
    def test_count(self): self.assertEqual(self.m.count("cpu"),5)
    def test_avg_label_filter(self): self.assertEqual(self.m.aggregate("cpu","avg",labels={"host":"a"}),25)
    def test_min_max_sum(self):
        self.assertEqual(self.m.aggregate("cpu","min"),10); self.assertEqual(self.m.aggregate("cpu","max"),100)
        self.assertEqual(self.m.aggregate("cpu","sum",labels={"host":"a"}),100)
    def test_percentiles(self):
        self.assertEqual(self.m.aggregate("cpu","p50",labels={"host":"a"}),25)
        self.assertGreater(self.m.aggregate("cpu","p95",labels={"host":"a"}),35)
    def test_window(self): self.assertEqual(self.m.aggregate("cpu","count",start=1060,end=1120,labels={"host":"a"}),2)
    def test_latest(self): self.assertEqual(self.m.latest("cpu",{"host":"a"}).value,40)
    def test_unknown_agg(self):
        with self.assertRaises(ValueError): self.m.aggregate("cpu","nope")
    def test_rate_counter(self):
        m=MetricsStore()
        for i in range(3): m.ingest(MetricSample("req",i*100,timestamp=i*10,kind="counter"))
        self.assertEqual(m.rate("req"),10)
    def test_rate_reset(self):
        m=MetricsStore()
        for ts,v in [(0,100),(10,200),(20,10)]: m.ingest(MetricSample("req",v,timestamp=ts,kind="counter"))
        self.assertAlmostEqual(m.rate("req"),5.5)
    def test_downsample(self):
        rows=self.m.downsample("cpu",120,labels={"host":"a"})
        self.assertEqual(rows[0]["count"],2); self.assertEqual(rows[0]["value"],15)
    def test_prune(self):
        self.assertEqual(self.m.prune(1120),3); self.assertEqual(self.m.count("cpu"),2)
    def test_summary(self):
        s=self.m.summary("cpu")["cpu"]; self.assertEqual(s["count"],5); self.assertEqual(s["last"],40)
    def test_export_import(self):
        m2=MetricsStore(); m2.import_samples(self.m.export()); self.assertEqual(m2.count(),5)
    def test_validation_bad_name(self):
        with self.assertRaises(ValidationError): MetricSample("bad name!",1)
    def test_validation_nan(self):
        with self.assertRaises(ValidationError): MetricSample("cpu",float("nan"))
    def test_cap_per_series(self):
        m=MetricsStore(max_per_series=3)
        for i in range(6): m.ingest(MetricSample("x",i,timestamp=i))
        self.assertEqual(m.count("x"),3); self.assertEqual(m.latest("x").value,5)

class TestLogs(unittest.TestCase):
    def setUp(self):
        self.logs=LogStore()
        self.logs.ingest(LogRecord("started","INFO",1000,"api"))
        self.logs.ingest(LogRecord("db timeout","ERROR",1010,"api"))
        self.logs.ingest(LogRecord("cache miss","WARN",1020,"worker"))
    def test_search_text(self): self.assertEqual(len(self.logs.search(text="TIMEOUT")),1)
    def test_search_level_service(self):
        self.assertEqual(len(self.logs.search(level="error",service="api")),1)
        self.assertEqual(len(self.logs.search(service="worker")),1)
    def test_error_rate(self): self.assertAlmostEqual(self.logs.error_rate(),1/3)
    def test_stats(self):
        s=self.logs.stats(); self.assertEqual(s["total"],3); self.assertEqual(s["by_level"]["ERROR"],1)
    def test_parse_plain(self):
        r=parse_line("2023-11-14T22:13:20+00:00 ERROR api boom happened")
        self.assertEqual((r.level,r.service,r.message),("ERROR","api","boom happened"))
    def test_parse_json(self):
        r=parse_line('{"message":"hi","level":"warn","service":"api","timestamp":5}')
        self.assertEqual(r.level,"WARN"); self.assertEqual(r.timestamp,5)
    def test_parse_fallback(self): self.assertEqual(parse_line("just words").message,"just words")
    def test_prune_and_top(self):
        self.assertEqual(self.logs.top_messages(1)[0][1],1)
        self.assertEqual(self.logs.prune(1015),2)
    def test_bad_level(self):
        with self.assertRaises(ValidationError): LogRecord("x","LOUD")
if __name__=="__main__": unittest.main()
