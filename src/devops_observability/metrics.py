"""In-memory time-series store with aggregation and downsampling."""
from __future__ import annotations
from collections import defaultdict
from .models import MetricSample
from .utils import mean, median, percentile, rate, stdev
AGGREGATORS={"avg":mean,"mean":mean,"min":lambda x:min(x) if x else 0.0,"max":lambda x:max(x) if x else 0.0,
 "sum":lambda x:float(sum(x)),"count":lambda x:float(len(x)),"last":lambda x:x[-1] if x else 0.0,
 "median":median,"stddev":stdev,"p50":lambda x:percentile(x,50),"p90":lambda x:percentile(x,90),
 "p95":lambda x:percentile(x,95),"p99":lambda x:percentile(x,99)}
class MetricsStore:
    def __init__(self,max_per_series=100000):
        self.max_per_series=max_per_series; self._series=defaultdict(list); self._kinds={}
    def ingest(self,sample:MetricSample):
        key=sample.series_key(); pts=self._series[key]; pts.append(sample); pts.sort(key=lambda s:s.timestamp)
        if len(pts)>self.max_per_series: del pts[:len(pts)-self.max_per_series]
        self._kinds[sample.name]=sample.kind; return sample
    def ingest_many(self,samples): return [self.ingest(s) for s in samples]
    def names(self): return sorted({k[0] for k in self._series})
    def series_keys(self): return sorted(self._series, key=str)
    def count(self,name=None):
        return sum(len(v) for k,v in self._series.items() if name is None or k[0]==name)
    def _match(self,name,labels=None):
        labels=labels or {}
        for (n,lab),pts in self._series.items():
            if n==name and all(dict(lab).get(k)==v for k,v in labels.items()): yield pts
    def query(self,name,start=None,end=None,labels=None):
        out=[]
        for pts in self._match(name,labels):
            out += [p for p in pts if (start is None or p.timestamp>=start) and (end is None or p.timestamp<=end)]
        return sorted(out,key=lambda p:p.timestamp)
    def aggregate(self,name,agg="avg",start=None,end=None,labels=None):
        if agg not in AGGREGATORS: raise ValueError(f"unknown aggregator {agg!r}; choose {sorted(AGGREGATORS)}")
        vals=[p.value for p in self.query(name,start,end,labels)]
        return AGGREGATORS[agg](vals)
    def rate(self,name,start=None,end=None,labels=None):
        pts=self.query(name,start,end,labels); return rate([(p.timestamp,p.value) for p in pts])
    def latest(self,name,labels=None):
        pts=self.query(name,labels=labels); return pts[-1] if pts else None
    def downsample(self,name,bucket_seconds,start=None,end=None,agg="avg",labels=None):
        if bucket_seconds<=0: raise ValueError("bucket_seconds must be positive")
        buckets=defaultdict(list)
        for p in self.query(name,start,end,labels): buckets[int(p.timestamp//bucket_seconds)*bucket_seconds].append(p.value)
        fn=AGGREGATORS[agg]; return [{"timestamp":float(t),"value":fn(v),"count":len(v)} for t,v in sorted(buckets.items())]
    def prune(self,older_than):
        removed=0
        for key in list(self._series):
            before=len(self._series[key]); self._series[key]=[p for p in self._series[key] if p.timestamp>=older_than]
            removed+=before-len(self._series[key])
            if not self._series[key]: del self._series[key]
        return removed
    def summary(self,name=None):
        names=[name] if name else self.names(); out={}
        for n in names:
            vals=[p.value for p in self.query(n)]
            if vals: out[n]={"count":len(vals),"avg":mean(vals),"min":min(vals),"max":max(vals),
                              "p95":percentile(vals,95),"last":vals[-1],"kind":self._kinds.get(n,"gauge")}
        return out
    def export(self): return [p.to_dict() for pts in self._series.values() for p in pts]
    def import_samples(self,rows): return self.ingest_many([MetricSample.from_dict(r) for r in rows])
