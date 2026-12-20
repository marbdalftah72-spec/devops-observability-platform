"""Retention policy enforcement across subsystems."""
from __future__ import annotations
from dataclasses import dataclass
from .utils import now_ts
@dataclass
class RetentionPolicy:
    metrics_seconds:float=7*86400; logs_seconds:float=7*86400; traces_seconds:float=3*86400
    def apply(self,platform,ts=None):
        ts=now_ts() if ts is None else ts
        return {"metrics_removed":platform.metrics.prune(ts-self.metrics_seconds),
                "logs_removed":platform.logs.prune(ts-self.logs_seconds),
                "spans_removed":platform.traces.prune(ts-self.traces_seconds),
                "applied_at":ts}
def compact_series(metrics,name,bucket_seconds=3600,agg="avg"):
    """Return downsampled points suitable for long-term storage."""
    return metrics.downsample(name,bucket_seconds,agg=agg)
