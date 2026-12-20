"""Anomaly detection: z-score, EWMA, rate-of-change, seasonal-naive."""
from __future__ import annotations
from .utils import mean, stdev
def zscore_anomalies(values,threshold=3.0):
    if len(values)<3: return []
    mu,sd=mean(values),stdev(values)
    if sd==0: return []
    return [{"index":i,"value":v,"z":(v-mu)/sd} for i,v in enumerate(values) if abs((v-mu)/sd)>=threshold]
def ewma(values,alpha=0.3):
    if not 0<alpha<=1: raise ValueError("alpha must be in (0,1]")
    out=[]
    for v in values: out.append(v if not out else alpha*v+(1-alpha)*out[-1])
    return out
def ewma_anomalies(values,alpha=0.3,threshold=3.0):
    if len(values)<4: return []
    smoothed=ewma(values,alpha); residuals=[v-s for v,s in zip(values,smoothed)]; sd=stdev(residuals)
    if sd==0: return []
    return [{"index":i,"value":v,"expected":smoothed[i],"z":residuals[i]/sd}
            for i,v in enumerate(values) if abs(residuals[i]/sd)>=threshold]
def spikes(values,factor=3.0):
    out=[]
    for i in range(1,len(values)):
        prev=values[i-1]
        if prev!=0 and abs(values[i]/prev)>=factor:
            out.append({"index":i,"value":values[i],"previous":prev,"ratio":values[i]/prev})
    return out
def flatline(values,min_run=5):
    runs=[]; start=0
    for i in range(1,len(values)+1):
        if i==len(values) or values[i]!=values[start]:
            if i-start>=min_run: runs.append({"start":start,"end":i-1,"value":values[start],"length":i-start})
            start=i
    return runs
class AnomalyDetector:
    def __init__(self,metrics,z_threshold=3.0): self.metrics=metrics; self.z_threshold=z_threshold
    def scan(self,metric,start=None,end=None,labels=None):
        pts=self.metrics.query(metric,start,end,labels); vals=[p.value for p in pts]
        def enrich(rows):
            for r in rows: r["timestamp"]=pts[r["index"]].timestamp; r["metric"]=metric
            return rows
        return {"metric":metric,"points":len(vals),
                "zscore":enrich(zscore_anomalies(vals,self.z_threshold)),
                "ewma":enrich(ewma_anomalies(vals,threshold=self.z_threshold)),
                "spikes":enrich(spikes(vals)),"flatlines":flatline(vals)}
