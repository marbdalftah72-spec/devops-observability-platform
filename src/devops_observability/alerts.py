"""Alert rules, evaluation, silences and deduplication."""
from __future__ import annotations
import operator
from dataclasses import dataclass, field
from .models import Alert
from .utils import fingerprint, now_ts
from .validation import require_name, require_choice, require_number
OPS={">":operator.gt,">=":operator.ge,"<":operator.lt,"<=":operator.le,"==":operator.eq,"!=":operator.ne}
@dataclass
class AlertRule:
    name:str; metric:str; operator:str=">"; threshold:float=0.0; severity:str="warning"
    agg:str="avg"; window:float=300.0; labels:dict=field(default_factory=dict); message:str=""
    for_seconds:float=0.0; enabled:bool=True
    def __post_init__(self):
        self.name=require_name(self.name,"rule.name"); self.metric=require_name(self.metric,"rule.metric")
        require_choice(self.operator,tuple(OPS),"rule.operator"); require_choice(self.severity,("info","warning","critical"),"rule.severity")
        self.threshold=require_number(self.threshold,"rule.threshold"); require_number(self.window,"rule.window",lo=1)
    def matches(self,value): return OPS[self.operator](value,self.threshold)
    def fingerprint(self): return fingerprint([self.name,self.metric,sorted(self.labels.items())])
    def describe(self): return self.message or f"{self.metric} {self.operator} {self.threshold}"
@dataclass
class Silence:
    rule:str; until:float; reason:str=""; labels:dict=field(default_factory=dict)
    def active(self,ts=None): return (now_ts() if ts is None else ts) < self.until
class AlertEngine:
    def __init__(self,metrics):
        self.metrics=metrics; self.rules={}; self.alerts={}; self.silences=[]; self._pending={}
    def add_rule(self,rule:AlertRule): self.rules[rule.name]=rule; return rule
    def remove_rule(self,name): return self.rules.pop(name,None) is not None
    def add_silence(self,silence:Silence): self.silences.append(silence); return silence
    def is_silenced(self,rule,ts=None):
        return any(s.rule in (rule.name,"*") and s.active(ts) for s in self.silences)
    def evaluate(self,ts=None):
        ts=now_ts() if ts is None else ts; fired=[]; resolved=[]
        for rule in self.rules.values():
            if not rule.enabled: continue
            value=self.metrics.aggregate(rule.metric,rule.agg,start=ts-rule.window,end=ts,labels=rule.labels)
            has_data=self.metrics.count(rule.metric)>0
            fp=rule.fingerprint()
            if has_data and rule.matches(value):
                if rule.for_seconds and ts-self._pending.setdefault(fp,ts) < rule.for_seconds: continue
                if fp not in self.alerts or not self.alerts[fp].active:
                    alert=Alert(rule=rule.name,severity=rule.severity,message=rule.describe(),
                                labels=dict(rule.labels),started_at=ts,value=value,
                                state="silenced" if self.is_silenced(rule,ts) else "firing")
                    self.alerts[fp]=alert; fired.append(alert)
                else: self.alerts[fp].value=value
            else:
                self._pending.pop(fp,None)
                if fp in self.alerts and self.alerts[fp].active:
                    resolved.append(self.alerts[fp].resolve(ts))
        return {"fired":fired,"resolved":resolved,"active":self.active_alerts()}
    def active_alerts(self): return [a for a in self.alerts.values() if a.active]
    def all_alerts(self): return list(self.alerts.values())
    def summary(self):
        from collections import Counter
        return {"rules":len(self.rules),"active":len(self.active_alerts()),
                "by_severity":dict(Counter(a.severity for a in self.active_alerts())),
                "silences":len([s for s in self.silences if s.active()])}
