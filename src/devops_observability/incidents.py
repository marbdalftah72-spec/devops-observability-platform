"""Incident lifecycle, correlation from alerts, MTTR reporting."""
from __future__ import annotations
from .models import Incident
from .utils import mean, now_ts
class IncidentManager:
    def __init__(self): self.incidents={}
    def create(self,title,severity="warning",alert_ids=None,assignee="",ts=None):
        inc=Incident(title=title,severity=severity,alert_ids=list(alert_ids or []),assignee=assignee)
        if ts is not None: inc.created_at=ts
        inc.timeline.append({"ts":inc.created_at,"state":"open","note":"created"})
        self.incidents[inc.id]=inc; return inc
    def from_alerts(self,alerts,ts=None):
        """Group firing alerts into one incident (critical wins)."""
        firing=[a for a in alerts if a.active]
        if not firing: return None
        sev="critical" if any(a.severity=="critical" for a in firing) else "warning"
        title="; ".join(sorted({a.rule for a in firing}))
        return self.create(f"Firing: {title}",sev,[a.id for a in firing],ts=ts)
    def get(self,iid):
        if iid not in self.incidents: raise KeyError(f"unknown incident {iid!r}")
        return self.incidents[iid]
    def transition(self,iid,state,note="",ts=None): return self.get(iid).transition(state,note,ts)
    def assign(self,iid,assignee): inc=self.get(iid); inc.assignee=assignee; return inc
    def open_incidents(self): return [i for i in self.incidents.values() if i.state!="resolved"]
    def stats(self):
        resolved=[i for i in self.incidents.values() if i.mttr is not None]
        return {"total":len(self.incidents),"open":len(self.open_incidents()),
                "resolved":len(resolved),"mttr_seconds":mean([i.mttr for i in resolved]) if resolved else None}
    def export(self): return [i.to_dict() for i in self.incidents.values()]
