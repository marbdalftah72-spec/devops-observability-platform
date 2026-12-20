"""Configuration loading/validation (JSON file, dict, env overrides)."""
from __future__ import annotations
import json, os
from dataclasses import dataclass, field
from .validation import ValidationError, require_number, require_positive_int
@dataclass
class Config:
    retention_seconds:float=86400*7
    max_samples_per_series:int=100000
    max_logs:int=100000
    evaluation_interval:float=15.0
    default_slo_target:float=0.999
    anomaly_z_threshold:float=3.0
    services:list=field(default_factory=list)
    def __post_init__(self):
        require_number(self.retention_seconds,"retention_seconds",lo=1)
        require_positive_int(self.max_samples_per_series,"max_samples_per_series")
        require_positive_int(self.max_logs,"max_logs")
        require_number(self.evaluation_interval,"evaluation_interval",lo=0.1)
        require_number(self.default_slo_target,"default_slo_target",lo=0,hi=1)
        require_number(self.anomaly_z_threshold,"anomaly_z_threshold",lo=0.1)
    @classmethod
    def from_dict(cls,d):
        known={f for f in cls.__dataclass_fields__}
        unknown=set(d)-known
        if unknown: raise ValidationError("config",f"unknown keys {sorted(unknown)}")
        return cls(**d)
    @classmethod
    def from_file(cls,path):
        with open(path,encoding="utf-8") as fh: return cls.from_dict(json.load(fh))
    @classmethod
    def from_env(cls,base=None,prefix="OBS_"):
        cfg=base or cls(); d=cfg.to_dict()
        for k in list(d):
            v=os.environ.get(prefix+k.upper())
            if v is not None:
                d[k]=json.loads(v) if v[:1] in "[{" else (float(v) if "." in v else int(v)) if v.replace(".","",1).isdigit() else v
        return cls.from_dict(d)
    def to_dict(self): return {k:getattr(self,k) for k in self.__dataclass_fields__}
