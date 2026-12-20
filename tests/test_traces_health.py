import unittest
from tests import *  # noqa
from devops_observability.traces import TraceStore
from devops_observability.health import HealthRegistry
from devops_observability.incidents import IncidentManager
from devops_observability.models import Alert

class TestTraces(unittest.TestCase):
    def setUp(self):
        self.t=TraceStore()
        root=self.t.start_span("GET /x",service="api",start=100)
        child=self.t.start_span("db.query",service="db",trace_id=root.trace_id,parent_id=root.span_id,start=100.1)
        child.finish(100.4); root.finish(100.5,status="error"); self.root=root
    def test_tree(self):
        tree=self.t.tree(self.root.trace_id)
        self.assertEqual(len(tree),1); self.assertEqual(tree[0]["children"][0]["span"]["name"],"db.query")
    def test_duration(self): self.assertAlmostEqual(self.t.trace_duration(self.root.trace_id),0.5)
    def test_slowest(self): self.assertEqual(self.t.slowest(1)[0].name,"GET /x")
    def test_service_stats(self):
        s=self.t.service_stats(); self.assertEqual(s["api"]["errors"],1); self.assertIn("db",s)
    def test_error_traces(self): self.assertEqual(self.t.error_traces(),[self.root.trace_id])
    def test_export_import(self):
        t2=TraceStore(); t2.import_spans(self.t.export()); self.assertEqual(len(t2.trace_ids()),1)
    def test_prune(self): self.assertEqual(self.t.prune(200),2)

class TestHealth(unittest.TestCase):
    def test_overall_up(self):
        h=HealthRegistry(); h.register("a",lambda:True,service="api")
        self.assertEqual(h.report()["overall"],"up")
    def test_critical_down(self):
        h=HealthRegistry(); h.register("a",lambda:False,service="api")
        self.assertEqual(h.report()["overall"],"down")
    def test_exception_is_down(self):
        h=HealthRegistry(); h.register("a",lambda:1/0,service="api")
        r=h.report(); self.assertEqual(r["checks"]["a"]["status"],"down"); self.assertIn("ZeroDivision",r["checks"]["a"]["detail"])
    def test_degraded_noncritical(self):
        h=HealthRegistry(); h.register("a",lambda:True,service="api")
        h.register("b",lambda:{"status":"degraded"},service="cache",critical=False)
        self.assertEqual(h.report()["overall"],"degraded")
    def test_dependency_propagation(self):
        h=HealthRegistry(); h.register("api",lambda:True,service="api")
        h.register("db",lambda:False,service="db"); h.add_dependency("api","db")
        self.assertEqual(h.report()["services"]["api"],"degraded")

class TestIncidents(unittest.TestCase):
    def test_lifecycle_mttr(self):
        m=IncidentManager(); inc=m.create("Outage","critical",ts=1000)
        m.transition(inc.id,"acknowledged",ts=1100); m.transition(inc.id,"resolved",ts=1600)
        self.assertEqual(inc.mttr,600); self.assertEqual(m.stats()["mttr_seconds"],600)
        self.assertEqual(len(inc.timeline),3)
    def test_from_alerts(self):
        m=IncidentManager(); a=Alert(rule="HighCPU",severity="critical")
        inc=m.from_alerts([a]); self.assertEqual(inc.severity,"critical"); self.assertEqual(inc.alert_ids,[a.id])
    def test_from_no_alerts(self): self.assertIsNone(IncidentManager().from_alerts([]))
    def test_unknown(self):
        with self.assertRaises(KeyError): IncidentManager().get("inc-nope")
    def test_assign(self):
        m=IncidentManager(); inc=m.create("x"); m.assign(inc.id,"oncall")
        self.assertEqual(m.open_incidents()[0].assignee,"oncall")
if __name__=="__main__": unittest.main()
