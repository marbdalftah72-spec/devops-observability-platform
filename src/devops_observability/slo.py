"""Service-level objectives, error budgets and burn rate."""
from __future__ import annotations
from dataclasses import dataclass
from .validation import require_name, require_number
@dataclass
class SLO:
    name:str; service:str; target:float=0.999; window_seconds:float=30*86400
    def __post_init__(self):
        self.name=require_name(self.name,"slo.name"); self.service=require_name(self.service,"slo.service")
        require_number(self.target,"slo.target",lo=0,hi=1)
        if self.target>=1: raise ValueError("slo.target must be < 1")
        require_number(self.window_seconds,"slo.window",lo=1)
    @property
    def error_budget_ratio(self): return 1-self.target
class SLOEngine:
    def __init__(self): self.slos={}; self._events={}  # name -> [(ts, good)]
    def add(self,slo:SLO): self.slos[slo.name]=slo; self._events.setdefault(slo.name,[]); return slo
    def record(self,name,good:bool,ts:float):
        if name not in self.slos: raise KeyError(f"unknown SLO {name!r}")
        self._events[name].append((float(ts),bool(good)))
    def record_counts(self,name,good,bad,ts):
        for _ in range(good): self.record(name,True,ts)
        for _ in range(bad): self.record(name,False,ts)
    def _window(self,name,now,window=None):
        slo=self.slos[name]; w=window or slo.window_seconds
        return [g for ts,g in self._events[name] if now-w <= ts <= now]
    def attainment(self,name,now,window=None):
        ev=self._window(name,now,window); return (sum(ev)/len(ev)) if ev else 1.0
    def error_budget_remaining(self,name,now,window=None):
        slo=self.slos[name]; ev=self._window(name,now,window)
        if not ev: return 1.0
        allowed=slo.error_budget_ratio*len(ev); bad=len(ev)-sum(ev)
        return 1.0-(bad/allowed if allowed else (1.0 if bad else 0.0))
    def burn_rate(self,name,now,window):
        """Observed error ratio / budgeted ratio over a short window. >1 burns too fast."""
        slo=self.slos[name]; ev=self._window(name,now,window)
        if not ev: return 0.0
        return ((len(ev)-sum(ev))/len(ev))/slo.error_budget_ratio
    def status(self,name,now):
        slo=self.slos[name]
        return {"name":name,"service":slo.service,"target":slo.target,
                "attainment":self.attainment(name,now),
                "budget_remaining":self.error_budget_remaining(name,now),
                "burn_rate_1h":self.burn_rate(name,now,3600),
                "burn_rate_6h":self.burn_rate(name,now,6*3600),
                "breached":self.attainment(name,now)<slo.target}
    def all_status(self,now): return [self.status(n,now) for n in sorted(self.slos)]
