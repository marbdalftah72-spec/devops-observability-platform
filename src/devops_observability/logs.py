"""Log ingestion, parsing, search and statistics."""
from __future__ import annotations
import json, re
from collections import Counter, defaultdict
from .models import LogRecord, LEVELS
from .utils import parse_iso
LINE_RE=re.compile(r"^(?P<ts>\S+)\s+(?P<level>DEBUG|INFO|WARN|WARNING|ERROR|CRITICAL)\s+(?P<service>[\w.\-]+)\s+(?P<msg>.*)$")
def parse_line(line:str, default_service="unknown") -> LogRecord:
    line=line.strip()
    if not line: raise ValueError("empty log line")
    if line.startswith("{"):
        d=json.loads(line)
        return LogRecord(message=d.get("message") or d.get("msg",""),level=d.get("level","INFO"),
            timestamp=d.get("timestamp",__import__("time").time()),service=d.get("service",default_service),
            labels=d.get("labels",{}),trace_id=d.get("trace_id",""))
    m=LINE_RE.match(line)
    if m:
        lvl=m.group("level"); lvl="WARN" if lvl=="WARNING" else lvl
        try: ts=parse_iso(m.group("ts"))
        except Exception: ts=float(m.group("ts"))
        return LogRecord(message=m.group("msg"),level=lvl,timestamp=ts,service=m.group("service"))
    return LogRecord(message=line,service=default_service)
class LogStore:
    def __init__(self,max_logs=100000): self.max_logs=max_logs; self._logs=[]
    def ingest(self,rec:LogRecord):
        self._logs.append(rec)
        if len(self._logs)>self.max_logs: del self._logs[:len(self._logs)-self.max_logs]
        return rec
    def ingest_line(self,line,**kw): return self.ingest(parse_line(line,**kw))
    def ingest_many(self,recs): return [self.ingest(r) for r in recs]
    def search(self,text=None,level=None,service=None,start=None,end=None,trace_id=None,limit=1000):
        out=[]
        for r in self._logs:
            if text and text.lower() not in r.message.lower(): continue
            if level and r.level!=level.upper(): continue
            if service and r.service!=service: continue
            if trace_id and r.trace_id!=trace_id: continue
            if start is not None and r.timestamp<start: continue
            if end is not None and r.timestamp>end: continue
            out.append(r)
        return out[-limit:] if limit else out
    def error_rate(self,service=None,start=None,end=None):
        rows=self.search(service=service,start=start,end=end,limit=0)
        if not rows: return 0.0
        return sum(1 for r in rows if r.level in ("ERROR","CRITICAL"))/len(rows)
    def stats(self):
        return {"total":len(self._logs),"by_level":dict(Counter(r.level for r in self._logs)),
                "by_service":dict(Counter(r.service for r in self._logs)),
                "error_rate":self.error_rate()}
    def top_messages(self,n=5):
        return Counter(r.message for r in self._logs).most_common(n)
    def prune(self,older_than):
        before=len(self._logs); self._logs=[r for r in self._logs if r.timestamp>=older_than]; return before-len(self._logs)
    def export(self): return [r.to_dict() for r in self._logs]
    def import_records(self,rows): return self.ingest_many([LogRecord.from_dict(r) for r in rows])
