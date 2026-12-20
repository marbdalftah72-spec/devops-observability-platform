"""Health checks registry with dependency rollup."""
from __future__ import annotations
import time
from collections import defaultdict
from .validation import require_choice, require_name
class HealthRegistry:
    def __init__(self): self._checks={}; self._results={}; self._deps=defaultdict(list)
    def register(self,name,fn,service="unknown",critical=True):
        require_name(name,"check.name")
        if not callable(fn): raise ValueError("check fn must be callable")
        self._checks[name]={"fn":fn,"service":service,"critical":critical}; return name
    def add_dependency(self,service,depends_on): self._deps[service].append(depends_on)
    def run(self,name=None):
        names=[name] if name else sorted(self._checks); out={}
        for n in names:
            if n not in self._checks: raise KeyError(f"unknown check {n!r}")
            start=time.time()
            try:
                raw=self._checks[n]["fn"]()
                status=raw.get("status","up") if isinstance(raw,dict) else ("up" if raw else "down")
                detail=raw.get("detail","") if isinstance(raw,dict) else ""
            except Exception as exc:  # a failing check is data, not a crash
                status,detail="down",f"{type(exc).__name__}: {exc}"
            require_choice(status,("up","degraded","down"),"check.status")
            out[n]={**{k:self._checks[n][k] for k in ("service","critical")},
                    "status":status,"detail":detail,"latency":time.time()-start,"checked_at":time.time()}
            self._results[n]=out[n]
        return out
    def overall(self):
        if not self._results: self.run()
        crit=[r for r in self._results.values() if r["critical"]]
        if any(r["status"]=="down" for r in crit): return "down"
        if any(r["status"]!="up" for r in self._results.values()): return "degraded"
        return "up"
    def service_status(self):
        if not self._results: self.run()
        by=defaultdict(list)
        for r in self._results.values(): by[r["service"]].append(r["status"])
        rank={"up":0,"degraded":1,"down":2}
        status={s:max(v,key=lambda x:rank[x]) for s,v in by.items()}
        # propagate one level of dependency degradation
        for svc,deps in self._deps.items():
            if any(status.get(d)=="down" for d in deps) and status.get(svc)=="up":
                status[svc]="degraded"
        return status
    def report(self):
        self.run(); return {"overall":self.overall(),"services":self.service_status(),"checks":dict(self._results)}
