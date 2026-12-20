"""Core data models (dataclasses, JSON-serialisable)."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from .utils import now_ts, new_id
from .validation import require_name, require_number, require_labels, require_choice, ValidationError

LEVELS=("DEBUG","INFO","WARN","ERROR","CRITICAL")
SEVERITIES=("info","warning","critical")
@dataclass
class MetricSample:
    name:str; value:float; timestamp:float=field(default_factory=now_ts); labels:dict=field(default_factory=dict); kind:str="gauge"
    def __post_init__(self):
        self.name=require_name(self.name,"metric.name"); self.value=require_number(self.value,"metric.value")
        self.timestamp=require_number(self.timestamp,"metric.timestamp",lo=0); self.labels=require_labels(self.labels)
        require_choice(self.kind,("gauge","counter","histogram"),"metric.kind")
    def series_key(self): return (self.name,tuple(sorted(self.labels.items())))
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls,d): return cls(**{k:d[k] for k in ("name","value","timestamp","labels","kind") if k in d})
@dataclass
class LogRecord:
    message:str; level:str="INFO"; timestamp:float=field(default_factory=now_ts); service:str="unknown"; labels:dict=field(default_factory=dict); trace_id:str=""
    def __post_init__(self):
        if not isinstance(self.message,str) or not self.message.strip(): raise ValidationError("log.message","must be non-empty")
        self.level=require_choice(str(self.level).upper(),LEVELS,"log.level"); self.labels=require_labels(self.labels)
        self.service=require_name(self.service,"log.service")
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls,d): return cls(**{k:d[k] for k in ("message","level","timestamp","service","labels","trace_id") if k in d})
@dataclass
class Span:
    name:str; trace_id:str; span_id:str=field(default_factory=lambda:new_id("sp-")); parent_id:str=""; service:str="unknown"
    start:float=field(default_factory=now_ts); end:float|None=None; status:str="ok"; attributes:dict=field(default_factory=dict)
    def __post_init__(self):
        if not isinstance(self.name,str) or not self.name.strip(): raise ValidationError("span.name","must be non-empty")
        self.name=self.name.strip(); require_choice(self.status,("ok","error","unset"),"span.status")
        if self.end is not None and self.end<self.start: raise ValidationError("span.end","must be >= start")
    @property
    def duration(self): return None if self.end is None else self.end-self.start
    def finish(self,end=None,status=None):
        self.end=now_ts() if end is None else end
        if status: self.status=require_choice(status,("ok","error","unset"),"span.status")
        return self
    def to_dict(self): d=asdict(self); d["duration"]=self.duration; return d
    @classmethod
    def from_dict(cls,d): return cls(**{k:d[k] for k in ("name","trace_id","span_id","parent_id","service","start","end","status","attributes") if k in d})
@dataclass
class Alert:
    rule:str; severity:str="warning"; message:str=""; labels:dict=field(default_factory=dict)
    id:str=field(default_factory=lambda:new_id("al-")); started_at:float=field(default_factory=now_ts)
    resolved_at:float|None=None; state:str="firing"; value:float|None=None
    def __post_init__(self):
        self.rule=require_name(self.rule,"alert.rule"); require_choice(self.severity,SEVERITIES,"alert.severity")
        require_choice(self.state,("firing","resolved","silenced"),"alert.state"); self.labels=require_labels(self.labels)
    @property
    def active(self): return self.state=="firing"
    def resolve(self,ts=None): self.state="resolved"; self.resolved_at=now_ts() if ts is None else ts; return self
    def to_dict(self): return asdict(self)
@dataclass
class Incident:
    title:str; severity:str="warning"; id:str=field(default_factory=lambda:new_id("inc-"))
    state:str="open"; created_at:float=field(default_factory=now_ts); resolved_at:float|None=None
    alert_ids:list=field(default_factory=list); timeline:list=field(default_factory=list); assignee:str=""
    def __post_init__(self):
        if not self.title.strip(): raise ValidationError("incident.title","must be non-empty")
        require_choice(self.severity,SEVERITIES,"incident.severity")
        require_choice(self.state,("open","acknowledged","mitigated","resolved"),"incident.state")
    def transition(self,state,note="",ts=None):
        require_choice(state,("open","acknowledged","mitigated","resolved"),"incident.state")
        ts=now_ts() if ts is None else ts; self.state=state
        self.timeline.append({"ts":ts,"state":state,"note":note})
        if state=="resolved": self.resolved_at=ts
        return self
    @property
    def mttr(self): return None if self.resolved_at is None else self.resolved_at-self.created_at
    def to_dict(self): d=asdict(self); d["mttr"]=self.mttr; return d
