import unittest
from tests import *  # noqa
from devops_observability import ObservabilityPlatform
from devops_observability.alerts import AlertRule, Silence
from devops_observability.slo import SLO, SLOEngine

class TestAlerts(unittest.TestCase):
    def setUp(self):
        self.p=ObservabilityPlatform()
        for i in range(5): self.p.ingest_metric("cpu",90,timestamp=1000+i*60)
        self.p.add_alert_rule(name="HighCPU",metric="cpu",operator=">",threshold=80,severity="critical",window=600)
    def test_fires(self):
        r=self.p.evaluate_alerts(ts=1300); self.assertEqual(len(r["fired"]),1)
        self.assertEqual(r["fired"][0].severity,"critical")
    def test_dedup(self):
        self.p.evaluate_alerts(ts=1300); r=self.p.evaluate_alerts(ts=1360)
        self.assertEqual(len(r["fired"]),0); self.assertEqual(len(r["active"]),1)
    def test_resolves(self):
        self.p.evaluate_alerts(ts=1300)
        for i in range(5): self.p.ingest_metric("cpu",10,timestamp=2000+i*60)
        r=self.p.evaluate_alerts(ts=2300)
        self.assertEqual(len(r["resolved"]),1); self.assertEqual(len(r["active"]),0)
    def test_no_data_no_fire(self):
        p=ObservabilityPlatform(); p.add_alert_rule(name="R",metric="missing",threshold=1)
        self.assertEqual(p.evaluate_alerts(ts=100)["fired"],[])
    def test_silence(self):
        self.p.add_silence("HighCPU",until=9999)
        r=self.p.evaluate_alerts(ts=1300); self.assertEqual(r["fired"][0].state,"silenced")
    def test_for_seconds(self):
        p=ObservabilityPlatform(); p.ingest_metric("cpu",99,timestamp=1000)
        p.add_alert_rule(name="Slow",metric="cpu",threshold=80,window=10000,for_seconds=120)
        self.assertEqual(p.evaluate_alerts(ts=1000)["fired"],[])
        self.assertEqual(len(p.evaluate_alerts(ts=1200)["fired"]),1)
    def test_rule_validation(self):
        with self.assertRaises(Exception): AlertRule(name="R",metric="m",operator="~")
    def test_summary_and_notify(self):
        self.p.evaluate_alerts(ts=1300)
        self.assertEqual(self.p.alerts.summary()["by_severity"]["critical"],1)
        self.assertEqual(len(self.p.notifications.history),1)

class TestSLO(unittest.TestCase):
    def setUp(self):
        self.e=SLOEngine(); self.e.add(SLO("avail","api",target=0.99,window_seconds=86400))
        self.e.record_counts("avail",good=990,bad=10,ts=5000)
    def test_attainment(self): self.assertAlmostEqual(self.e.attainment("avail",5000),0.99)
    def test_budget_exhausted(self): self.assertAlmostEqual(self.e.error_budget_remaining("avail",5000),0.0)
    def test_burn_rate(self): self.assertAlmostEqual(self.e.burn_rate("avail",5000,3600),1.0)
    def test_status(self):
        s=self.e.status("avail",5000); self.assertFalse(s["breached"]); self.assertEqual(s["service"],"api")
    def test_breach(self):
        self.e.record_counts("avail",good=0,bad=50,ts=5100)
        self.assertTrue(self.e.status("avail",5100)["breached"])
    def test_unknown(self):
        with self.assertRaises(KeyError): self.e.record("nope",True,1)
    def test_target_validation(self):
        with self.assertRaises(ValueError): SLO("x","api",target=1.0)
    def test_empty_window(self): self.assertEqual(self.e.attainment("avail",10**9),1.0)
if __name__=="__main__": unittest.main()
