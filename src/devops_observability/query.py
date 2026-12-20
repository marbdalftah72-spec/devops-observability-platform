"""Tiny query language:  avg(cpu{host="a"}) > 80  /  rate(requests)  /  p95(latency)."""
from __future__ import annotations
import re
from .alerts import OPS
QUERY_RE=re.compile(r"^\s*(?:(?P<agg>avg|mean|min|max|sum|count|last|median|stddev|p50|p90|p95|p99|rate)\s*\(\s*)?"
    r"(?P<metric>[a-zA-Z_][\w.\-]*)"
    r"(?:\s*\{(?P<labels>[^}]*)\})?\s*\)?"
    r"(?:\s*(?P<op>>=|<=|==|!=|>|<)\s*(?P<threshold>-?\d+(?:\.\d+)?))?\s*$")
def parse_query(text:str) -> dict:
    m=QUERY_RE.match(text or "")
    if not m: raise ValueError(f"cannot parse query: {text!r}")
    labels={}
    if m.group("labels"):
        for part in m.group("labels").split(","):
            if "=" not in part: raise ValueError(f"bad label matcher {part!r}")
            k,v=part.split("=",1); labels[k.strip()]=v.strip().strip('"').strip("'")
    return {"agg":m.group("agg") or "last","metric":m.group("metric"),"labels":labels,
            "operator":m.group("op"),"threshold":float(m.group("threshold")) if m.group("threshold") else None}
def evaluate_query(metrics,text,start=None,end=None):
    q=parse_query(text)
    value=(metrics.rate(q["metric"],start,end,q["labels"]) if q["agg"]=="rate"
           else metrics.aggregate(q["metric"],q["agg"],start,end,q["labels"]))
    result={**q,"value":value}
    if q["operator"]: result["matches"]=OPS[q["operator"]](value,q["threshold"])
    return result
