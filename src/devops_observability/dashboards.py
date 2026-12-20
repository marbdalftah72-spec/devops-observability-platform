"""Dashboard definitions: panels bound to queries, rendered as data/text."""
from __future__ import annotations
from dataclasses import dataclass, field
from .query import evaluate_query, parse_query
from .utils import slugify
from .validation import ValidationError
@dataclass
class Panel:
    title:str; query:str; kind:str="stat"; unit:str=""
    def __post_init__(self):
        if not self.title.strip(): raise ValidationError("panel.title","must be non-empty")
        if self.kind not in ("stat","timeseries","table","text"): raise ValidationError("panel.kind","unknown kind")
        parse_query(self.query)  # validate eagerly
@dataclass
class Dashboard:
    title:str; panels:list=field(default_factory=list); tags:list=field(default_factory=list)
    @property
    def slug(self): return slugify(self.title)
    def add_panel(self,panel): self.panels.append(panel); return panel
    def render(self,metrics,start=None,end=None):
        rows=[]
        for p in self.panels:
            r=evaluate_query(metrics,p.query,start,end)
            rows.append({"title":p.title,"kind":p.kind,"unit":p.unit,"query":p.query,"value":r["value"]})
        return {"title":self.title,"slug":self.slug,"tags":list(self.tags),"panels":rows}
    def render_text(self,metrics,start=None,end=None):
        d=self.render(metrics,start,end); lines=[f"# {d['title']}"]
        for p in d["panels"]: lines.append(f"- {p['title']}: {p['value']:.4g} {p['unit']}".rstrip())
        return "\n".join(lines)
class DashboardRegistry:
    def __init__(self): self._dash={}
    def add(self,dash): self._dash[dash.slug]=dash; return dash
    def get(self,slug):
        if slug not in self._dash: raise KeyError(f"unknown dashboard {slug!r}")
        return self._dash[slug]
    def list(self): return sorted(self._dash)
    @classmethod
    def default(cls):
        reg=cls(); d=Dashboard("Service Overview",tags=["default"])
        d.add_panel(Panel("CPU avg","avg(cpu_usage)",unit="%"))
        d.add_panel(Panel("Memory avg","avg(memory_usage)",unit="%"))
        d.add_panel(Panel("Request rate","rate(http_requests_total)",unit="req/s"))
        d.add_panel(Panel("Latency p95","p95(http_latency_seconds)",unit="s"))
        reg.add(d); return reg
