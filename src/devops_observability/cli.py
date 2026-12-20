"""Command-line interface: demo, report, query, ingest, snapshot, serve."""
from __future__ import annotations
import argparse, json, sys
from .platform import ObservabilityPlatform, demo_platform
from .store import load_snapshot, save_snapshot
def build_parser():
    p=argparse.ArgumentParser(prog="obs",description="DevOps Observability Platform")
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("demo",help="run deterministic demo and print a report")
    r=sub.add_parser("report",help="print report from demo data or a snapshot")
    r.add_argument("--format",choices=["markdown","json","text"],default="markdown")
    r.add_argument("--snapshot",help="snapshot JSON to load instead of demo data")
    q=sub.add_parser("query",help="evaluate a query against demo data")
    q.add_argument("query")
    ing=sub.add_parser("ingest-metric",help="ingest one metric into a snapshot file")
    ing.add_argument("name"); ing.add_argument("value",type=float)
    ing.add_argument("--snapshot",required=True); ing.add_argument("--label",action="append",default=[])
    snap=sub.add_parser("snapshot",help="write demo data to a snapshot JSON file")
    snap.add_argument("path")
    s=sub.add_parser("serve",help="serve the HTTP API")
    s.add_argument("--host",default="127.0.0.1"); s.add_argument("--port",type=int,default=8765)
    sub.add_parser("status",help="print demo platform status as JSON")
    return p
def _load(path):
    p=ObservabilityPlatform(); load_snapshot(p,path); return p
def main(argv=None,out=None):
    out=out or sys.stdout; args=build_parser().parse_args(argv)
    if args.command=="demo":
        p=demo_platform(); p.evaluate_alerts(ts=1_700_000_000+3600)
        print(p.report_markdown(ts=1_700_000_000+3600),file=out)
    elif args.command=="report":
        p=_load(args.snapshot) if args.snapshot else demo_platform()
        print({"markdown":p.report_markdown,"json":p.report_json,"text":p.report_text}[args.format](),file=out)
    elif args.command=="query":
        print(json.dumps(demo_platform().query(args.query),indent=2),file=out)
    elif args.command=="ingest-metric":
        try: p=_load(args.snapshot)
        except FileNotFoundError: p=ObservabilityPlatform()
        labels=dict(kv.split("=",1) for kv in args.label)
        sample=p.ingest_metric(args.name,args.value,labels=labels)
        save_snapshot(p,args.snapshot); print(json.dumps(sample.to_dict()),file=out)
    elif args.command=="snapshot":
        save_snapshot(demo_platform(),args.path); print(f"wrote {args.path}",file=out)
    elif args.command=="status":
        print(json.dumps(demo_platform().status(),indent=2),file=out)
    elif args.command=="serve":
        from .server import serve; serve(args.host,args.port)
    return 0
if __name__=="__main__": raise SystemExit(main())
