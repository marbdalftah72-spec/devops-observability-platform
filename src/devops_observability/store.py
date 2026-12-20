"""Persistence: JSON snapshot export/import and SQLite storage."""
from __future__ import annotations
import json, os, sqlite3
SCHEMA="""
CREATE TABLE IF NOT EXISTS samples(name TEXT,value REAL,ts REAL,labels TEXT,kind TEXT);
CREATE TABLE IF NOT EXISTS logs(message TEXT,level TEXT,ts REAL,service TEXT,labels TEXT,trace_id TEXT);
CREATE TABLE IF NOT EXISTS spans(span_id TEXT PRIMARY KEY,trace_id TEXT,name TEXT,service TEXT,start REAL,end REAL,status TEXT,data TEXT);
CREATE INDEX IF NOT EXISTS idx_samples ON samples(name,ts);
CREATE INDEX IF NOT EXISTS idx_logs ON logs(service,ts);
"""
class SQLiteStore:
    def __init__(self,path=":memory:"):
        self.path=path; self.conn=sqlite3.connect(path); self.conn.executescript(SCHEMA)
    def save_metrics(self,rows):
        self.conn.executemany("INSERT INTO samples VALUES(?,?,?,?,?)",
            [(r["name"],r["value"],r["timestamp"],json.dumps(r["labels"]),r["kind"]) for r in rows]); self.conn.commit()
        return len(rows)
    def load_metrics(self,name=None):
        q="SELECT name,value,ts,labels,kind FROM samples"; args=()
        if name: q+=" WHERE name=?"; args=(name,)
        return [{"name":n,"value":v,"timestamp":t,"labels":json.loads(l),"kind":k}
                for n,v,t,l,k in self.conn.execute(q+" ORDER BY ts",args)]
    def save_logs(self,rows):
        self.conn.executemany("INSERT INTO logs VALUES(?,?,?,?,?,?)",
            [(r["message"],r["level"],r["timestamp"],r["service"],json.dumps(r["labels"]),r["trace_id"]) for r in rows])
        self.conn.commit(); return len(rows)
    def load_logs(self,service=None):
        q="SELECT message,level,ts,service,labels,trace_id FROM logs"; args=()
        if service: q+=" WHERE service=?"; args=(service,)
        return [{"message":m,"level":lv,"timestamp":t,"service":s,"labels":json.loads(l),"trace_id":tid}
                for m,lv,t,s,l,tid in self.conn.execute(q+" ORDER BY ts",args)]
    def save_spans(self,rows):
        self.conn.executemany("INSERT OR REPLACE INTO spans VALUES(?,?,?,?,?,?,?,?)",
            [(r["span_id"],r["trace_id"],r["name"],r["service"],r["start"],r["end"],r["status"],json.dumps(r)) for r in rows])
        self.conn.commit(); return len(rows)
    def load_spans(self,trace_id=None):
        q="SELECT data FROM spans"; args=()
        if trace_id: q+=" WHERE trace_id=?"; args=(trace_id,)
        return [json.loads(r[0]) for r in self.conn.execute(q,args)]
    def counts(self):
        return {t:self.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("samples","logs","spans")}
    def close(self): self.conn.close()
def save_snapshot(platform,path):
    data=platform.export_all()
    tmp=f"{path}.tmp"
    with open(tmp,"w",encoding="utf-8") as fh: json.dump(data,fh,indent=2,sort_keys=True)
    os.replace(tmp,path); return path
def load_snapshot(platform,path):
    with open(path,encoding="utf-8") as fh: data=json.load(fh)
    return platform.import_all(data)
