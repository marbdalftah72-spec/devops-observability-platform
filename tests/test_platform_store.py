import json, os, tempfile, unittest
from tests import *  # noqa
from devops_observability import ObservabilityPlatform, demo_platform, Config
from devops_observability.store import SQLiteStore, save_snapshot, load_snapshot
from devops_observability.dashboards import Dashboard, Panel
from devops_observability.notifications import MemoryChannel, NotificationRouter
from devops_observability.validation import ValidationError

class TestPlatform(unittest.TestCase):
    def test_demo_status(self):
        s=demo_platform().status(ts=1_700_003_600)
        self.assertEqual(s["samples"],240); self.assertEqual(s["traces"],1); self.assertIn("api-availability",s["slos"])
    def test_report_formats(self):
        p=demo_platform(); md=p.report_markdown(ts=1_700_003_600)
        self.assertIn("# Observability Report",md); self.assertIn("cpu_usage",md)
        self.assertIn("metrics",json.loads(p.report_json(ts=1_700_003_600)))
        self.assertIn("Health=up",p.report_text(ts=1_700_003_600))
    def test_dashboard(self):
        d=demo_platform().dashboard()
        self.assertEqual(d["slug"],"service-overview"); self.assertEqual(len(d["panels"]),4)
    def test_custom_dashboard_text(self):
        p=ObservabilityPlatform(); p.ingest_metric("cpu",42,timestamp=1)
        d=Dashboard("Mine"); d.add_panel(Panel("CPU","avg(cpu)",unit="%"))
        self.assertIn("42",d.render_text(p.metrics))
    def test_panel_validates_query(self):
        with self.assertRaises(ValueError): Panel("Bad","avg(cpu >>")
    def test_retention(self):
        p=ObservabilityPlatform(); p.ingest_metric("cpu",1,timestamp=100)
        p.ingest_log("old","INFO","api",timestamp=100)
        out=p.apply_retention(ts=100+8*86400)
        self.assertEqual(out["metrics_removed"],1); self.assertEqual(out["logs_removed"],1)
    def test_export_import_roundtrip(self):
        p=demo_platform(); q=ObservabilityPlatform(); counts=q.import_all(p.export_all())
        self.assertEqual(counts,{"metrics":240,"logs":64,"spans":2})
    def test_config_validation(self):
        with self.assertRaises(ValidationError): Config.from_dict({"nope":1})
        with self.assertRaises(ValidationError): Config(default_slo_target=2)
    def test_config_env(self):
        os.environ["OBS_EVALUATION_INTERVAL"]="30"
        try: self.assertEqual(Config.from_env().evaluation_interval,30)
        finally: del os.environ["OBS_EVALUATION_INTERVAL"]

class TestStore(unittest.TestCase):
    def test_sqlite_roundtrip(self):
        p=demo_platform(); store=SQLiteStore()
        store.save_metrics(p.metrics.export()); store.save_logs(p.logs.export()); store.save_spans(p.traces.export())
        self.assertEqual(store.counts(),{"samples":240,"logs":64,"spans":2})
        self.assertEqual(len(store.load_metrics("cpu_usage")),60)
        self.assertEqual(len(store.load_logs("api")),64)
        self.assertEqual(len(store.load_spans()),2); store.close()
    def test_snapshot_file(self):
        with tempfile.TemporaryDirectory() as d:
            path=os.path.join(d,"snap.json"); save_snapshot(demo_platform(),path)
            q=ObservabilityPlatform(); counts=load_snapshot(q,path)
            self.assertEqual(counts["metrics"],240)

class TestNotifications(unittest.TestCase):
    def test_routing(self):
        r=NotificationRouter(); crit=MemoryChannel("pager"); r.add_channel(crit); r.add_channel(MemoryChannel("chat"))
        r.route("critical","pager")
        out=r.notify("down","api down","critical")
        self.assertEqual([m["channel"] for m in out["sent"]],["pager"])
    def test_throttle(self):
        r=NotificationRouter(throttle_seconds=60); r.add_channel(MemoryChannel("chat"))
        self.assertFalse(r.notify("x","y",ts=1000)["throttled"])
        self.assertTrue(r.notify("x","y",ts=1030)["throttled"])
        self.assertFalse(r.notify("x","y",ts=2000)["throttled"])
    def test_unknown_channel(self):
        with self.assertRaises(KeyError): NotificationRouter().route("critical","nope")
if __name__=="__main__": unittest.main()
