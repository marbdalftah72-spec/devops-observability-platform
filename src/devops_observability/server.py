"""WSGI HTTP API (stdlib wsgiref) exposing the platform as JSON endpoints.

Routes:
  GET  /health            overall status
  GET  /api/status        platform counters
  GET  /api/report        full report (JSON) ; ?format=markdown|text
  GET  /api/metrics       metric summaries
  GET  /api/query?q=...   evaluate query language
  GET  /api/logs?text=&level=&service=
  GET  /api/alerts        active alerts
  POST /api/metrics       ingest one sample {"name","value",...}
  POST /api/logs          ingest one log {"message","level","service"}
  POST /api/evaluate      evaluate alert rules
"""
from __future__ import annotations
import json
from urllib.parse import parse_qs
from .platform import ObservabilityPlatform, demo_platform
def _json(start_response,status,payload):
    body=json.dumps(payload,default=str).encode()
    start_response(status,[("Content-Type","application/json"),("Content-Length",str(len(body)))])
    return [body]
def make_app(platform=None):
    p=platform or demo_platform()
    def app(environ,start_response):
        method=environ.get("REQUEST_METHOD","GET"); path=environ.get("PATH_INFO","/")
        qs={k:v[0] for k,v in parse_qs(environ.get("QUERY_STRING","")).items()}
        try:
            if method=="GET" and path in ("/","/health"):
                return _json(start_response,"200 OK",{"status":"up",**p.status()})
            if method=="GET" and path=="/api/status": return _json(start_response,"200 OK",p.status())
            if method=="GET" and path=="/api/metrics": return _json(start_response,"200 OK",p.metrics.summary())
            if method=="GET" and path=="/api/alerts":
                return _json(start_response,"200 OK",[a.to_dict() for a in p.alerts.active_alerts()])
            if method=="GET" and path=="/api/query":
                if "q" not in qs: return _json(start_response,"400 Bad Request",{"error":"missing q"})
                return _json(start_response,"200 OK",p.query(qs["q"]))
            if method=="GET" and path=="/api/logs":
                rows=p.search_logs(text=qs.get("text"),level=qs.get("level"),service=qs.get("service"))
                return _json(start_response,"200 OK",[r.to_dict() for r in rows])
            if method=="GET" and path=="/api/report":
                fmt=qs.get("format","json")
                if fmt in ("markdown","text"):
                    body=(p.report_markdown() if fmt=="markdown" else p.report_text()).encode()
                    start_response("200 OK",[("Content-Type","text/plain; charset=utf-8"),
                                              ("Content-Length",str(len(body)))]); return [body]
                return _json(start_response,"200 OK",p.report())
            if method=="POST" and path in ("/api/metrics","/api/logs","/api/evaluate"):
                length=int(environ.get("CONTENT_LENGTH") or 0)
                data=json.loads(environ["wsgi.input"].read(length) or b"{}")
                if path=="/api/metrics":
                    s=p.ingest_metric(data["name"],data["value"],data.get("timestamp"),
                                      data.get("labels"),data.get("kind","gauge"))
                    return _json(start_response,"201 Created",s.to_dict())
                if path=="/api/logs":
                    r=p.ingest_log(data["message"],data.get("level","INFO"),data.get("service","unknown"))
                    return _json(start_response,"201 Created",r.to_dict())
                result=p.evaluate_alerts()
                return _json(start_response,"200 OK",{"fired":[a.to_dict() for a in result["fired"]],
                                                      "active":[a.to_dict() for a in result["active"]]})
            return _json(start_response,"404 Not Found",{"error":f"no route {method} {path}"})
        except (KeyError,ValueError) as exc:
            return _json(start_response,"400 Bad Request",{"error":str(exc)})
    app.platform=p; return app
def serve(host="127.0.0.1",port=8765,platform=None):
    from wsgiref.simple_server import make_server
    with make_server(host,port,make_app(platform)) as httpd:
        print(f"Serving on http://{host}:{port} (Ctrl+C to stop)"); httpd.serve_forever()
