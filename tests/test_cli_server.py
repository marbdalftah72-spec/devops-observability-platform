import io, json, os, tempfile, unittest
from tests import *  # noqa
from devops_observability.cli import main
from devops_observability.server import make_app
from devops_observability import demo_platform

def call(app,method,path,qs="",body=None):
    raw=json.dumps(body).encode() if body is not None else b""
    env={"REQUEST_METHOD":method,"PATH_INFO":path,"QUERY_STRING":qs,
         "CONTENT_LENGTH":str(len(raw)),"wsgi.input":io.BytesIO(raw)}
    captured={}
    def start(status,headers): captured["status"]=status
    payload=b"".join(app(env,start))
    return captured["status"],payload

class TestCLI(unittest.TestCase):
    def run_cli(self,argv):
        out=io.StringIO(); self.assertEqual(main(argv,out=out),0); return out.getvalue()
    def test_demo(self): self.assertIn("Observability Report",self.run_cli(["demo"]))
    def test_status(self): self.assertEqual(json.loads(self.run_cli(["status"]))["samples"],240)
    def test_query(self): self.assertIn('"value"',self.run_cli(["query","avg(cpu_usage)"]))
    def test_report_json(self): self.assertIn('"metrics"',self.run_cli(["report","--format","json"]))
    def test_snapshot_and_ingest(self):
        with tempfile.TemporaryDirectory() as d:
            path=os.path.join(d,"s.json")
            self.assertIn("wrote",self.run_cli(["snapshot",path]))
            out=self.run_cli(["ingest-metric","queue_depth","7","--snapshot",path,"--label","host=a"])
            self.assertEqual(json.loads(out)["value"],7.0)
            self.assertIn("queue_depth",self.run_cli(["report","--snapshot",path]))

class TestServer(unittest.TestCase):
    def setUp(self): self.app=make_app(demo_platform())
    def test_health(self):
        status,body=call(self.app,"GET","/health")
        self.assertTrue(status.startswith("200")); self.assertEqual(json.loads(body)["status"],"up")
    def test_metrics_endpoint(self):
        _,body=call(self.app,"GET","/api/metrics"); self.assertIn("cpu_usage",json.loads(body))
    def test_query_endpoint(self):
        _,body=call(self.app,"GET","/api/query","q=avg(cpu_usage)")
        self.assertGreater(json.loads(body)["value"],0)
    def test_query_missing_param(self):
        status,_=call(self.app,"GET","/api/query"); self.assertTrue(status.startswith("400"))
    def test_post_metric_and_log(self):
        status,_=call(self.app,"POST","/api/metrics",body={"name":"queue_depth","value":3})
        self.assertTrue(status.startswith("201"))
        status,_=call(self.app,"POST","/api/logs",body={"message":"hello","level":"WARN","service":"api"})
        self.assertTrue(status.startswith("201"))
        _,body=call(self.app,"GET","/api/logs","text=hello"); self.assertEqual(len(json.loads(body)),1)
    def test_post_invalid(self):
        status,_=call(self.app,"POST","/api/metrics",body={"name":"bad name","value":1})
        self.assertTrue(status.startswith("400"))
    def test_report_markdown(self):
        _,body=call(self.app,"GET","/api/report","format=markdown")
        self.assertIn(b"# Observability Report",body)
    def test_404(self):
        status,_=call(self.app,"GET","/nope"); self.assertTrue(status.startswith("404"))
    def test_evaluate(self):
        status,body=call(self.app,"POST","/api/evaluate",body={})
        self.assertTrue(status.startswith("200")); self.assertIn("active",json.loads(body))
if __name__=="__main__": unittest.main()
