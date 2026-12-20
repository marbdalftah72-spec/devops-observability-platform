"""Distributed trace store: spans, trees, latency analysis."""
from __future__ import annotations
from collections import defaultdict, Counter
from .models import Span
from .utils import new_id, percentile, mean
class TraceStore:
    def __init__(self): self._spans={}; self._by_trace=defaultdict(list)
    def start_span(self,name,service="unknown",trace_id=None,parent_id="",attributes=None,start=None):
        kw=dict(name=name,service=service,trace_id=trace_id or new_id("tr-"),parent_id=parent_id,attributes=attributes or {})
        if start is not None: kw["start"]=start
        return self.ingest(Span(**kw))
    def ingest(self,span:Span):
        self._spans[span.span_id]=span
        if span not in self._by_trace[span.trace_id]: self._by_trace[span.trace_id].append(span)
        return span
    def get_trace(self,trace_id): return sorted(self._by_trace.get(trace_id,[]),key=lambda s:s.start)
    def trace_ids(self): return sorted(self._by_trace)
    def tree(self,trace_id):
        spans=self.get_trace(trace_id); by_id={s.span_id:s for s in spans}; children=defaultdict(list); roots=[]
        for s in spans:
            (children[s.parent_id] if s.parent_id in by_id else roots).append(s)
        def node(s): return {"span":s.to_dict(),"children":[node(c) for c in children.get(s.span_id,[])]}
        return [node(r) for r in roots]
    def trace_duration(self,trace_id):
        spans=[s for s in self.get_trace(trace_id) if s.end is not None]
        return (max(s.end for s in spans)-min(s.start for s in spans)) if spans else None
    def slowest(self,n=5,service=None):
        spans=[s for s in self._spans.values() if s.duration is not None and (service is None or s.service==service)]
        return sorted(spans,key=lambda s:-s.duration)[:n]
    def service_stats(self):
        groups=defaultdict(list); errors=Counter()
        for s in self._spans.values():
            if s.duration is not None: groups[s.service].append(s.duration)
            if s.status=="error": errors[s.service]+=1
        return {svc:{"spans":len(v),"avg_duration":mean(v),"p95_duration":percentile(v,95),"errors":errors[svc]}
                for svc,v in groups.items()}
    def error_traces(self): return sorted({s.trace_id for s in self._spans.values() if s.status=="error"})
    def prune(self,older_than):
        doomed=[sid for sid,s in self._spans.items() if s.start<older_than]
        for sid in doomed:
            s=self._spans.pop(sid); self._by_trace[s.trace_id].remove(s)
        return len(doomed)
    def export(self): return [s.to_dict() for s in self._spans.values()]
    def import_spans(self,rows): return [self.ingest(Span.from_dict(r)) for r in rows]
