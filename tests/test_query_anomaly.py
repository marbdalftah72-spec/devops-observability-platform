import unittest
from tests import *  # noqa
from devops_observability import ObservabilityPlatform
from devops_observability.query import parse_query, evaluate_query
from devops_observability import anomaly
from devops_observability.utils import percentile, human_duration, slugify, rate

class TestQuery(unittest.TestCase):
    def setUp(self):
        self.p=ObservabilityPlatform()
        for i,v in enumerate([10,20,30]): self.p.ingest_metric("cpu",v,timestamp=1000+i,labels={"host":"a"})
    def test_parse_full(self):
        q=parse_query('avg(cpu{host="a"}) > 15')
        self.assertEqual((q["agg"],q["metric"],q["labels"],q["operator"],q["threshold"]),
                         ("avg","cpu",{"host":"a"},">",15.0))
    def test_parse_bare(self): self.assertEqual(parse_query("cpu")["agg"],"last")
    def test_evaluate(self):
        r=self.p.query("avg(cpu) > 15"); self.assertEqual(r["value"],20); self.assertTrue(r["matches"])
    def test_evaluate_false(self): self.assertFalse(self.p.query("max(cpu) < 5")["matches"])
    def test_parse_error(self):
        with self.assertRaises(ValueError): parse_query("avg(cpu >>")
    def test_rate_query(self):
        p=ObservabilityPlatform()
        for i in range(3): p.ingest_metric("req",i*50,timestamp=i*10,kind="counter")
        self.assertEqual(p.query("rate(req)")["value"],5)

class TestAnomaly(unittest.TestCase):
    def test_zscore(self):
        vals=[10]*20+[100]; hits=anomaly.zscore_anomalies(vals,threshold=3)
        self.assertEqual([h["index"] for h in hits],[20])
    def test_zscore_flat(self): self.assertEqual(anomaly.zscore_anomalies([5]*10),[])
    def test_ewma(self): self.assertEqual(anomaly.ewma([10,20],alpha=0.5),[10,15])
    def test_ewma_bad_alpha(self):
        with self.assertRaises(ValueError): anomaly.ewma([1],alpha=0)
    def test_spikes(self): self.assertEqual(anomaly.spikes([1,2,20])[0]["index"],2)
    def test_flatline(self):
        runs=anomaly.flatline([1,7,7,7,7,7,2],min_run=5)
        self.assertEqual(runs[0]["length"],5)
    def test_detector_scan(self):
        p=ObservabilityPlatform()
        for i in range(21): p.ingest_metric("cpu",100 if i==20 else 10,timestamp=1000+i)
        scan=p.scan_anomalies("cpu"); self.assertEqual(scan["points"],21)
        self.assertTrue(scan["zscore"])

class TestUtils(unittest.TestCase):
    def test_percentile(self): self.assertEqual(percentile([1,2,3,4],50),2.5)
    def test_percentile_empty(self): self.assertEqual(percentile([],95),0.0)
    def test_human_duration(self):
        self.assertEqual(human_duration(90),"1m30s"); self.assertEqual(human_duration(90000),"1d01h")
    def test_slugify(self): self.assertEqual(slugify("Service Overview!"),"service-overview")
    def test_rate(self): self.assertEqual(rate([(0,0),(10,100)]),10)
if __name__=="__main__": unittest.main()
