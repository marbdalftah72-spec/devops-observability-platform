"""Validation helpers raising ValidationError with field context."""
from __future__ import annotations
import math, re
class ValidationError(ValueError):
    def __init__(self, field, message):
        super().__init__(f"{field}: {message}"); self.field=field; self.message=message
NAME_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_.\-]*$")
def require_name(v, field="name"):
    if not isinstance(v,str) or not v.strip(): raise ValidationError(field,"must be a non-empty string")
    if not NAME_RE.match(v.strip()): raise ValidationError(field,f"invalid characters in {v!r}")
    return v.strip()
def require_number(v, field="value", lo=None, hi=None):
    if isinstance(v,bool) or not isinstance(v,(int,float)): raise ValidationError(field,"must be a number")
    if math.isnan(v) or math.isinf(v): raise ValidationError(field,"must be finite")
    if lo is not None and v<lo: raise ValidationError(field,f"must be >= {lo}")
    if hi is not None and v>hi: raise ValidationError(field,f"must be <= {hi}")
    return float(v)
def require_labels(v, field="labels"):
    if v is None: return {}
    if not isinstance(v,dict): raise ValidationError(field,"must be an object")
    out={}
    for k,val in v.items():
        require_name(str(k),field); out[str(k)]=str(val)
    return out
def require_choice(v, choices, field="value"):
    if v not in choices: raise ValidationError(field,f"must be one of {sorted(choices)}")
    return v
def require_positive_int(v, field="value"):
    if isinstance(v,bool) or not isinstance(v,int) or v<=0: raise ValidationError(field,"must be a positive integer")
    return v
def optional_str(v, field="value", default=""):
    if v is None: return default
    if not isinstance(v,str): raise ValidationError(field,"must be a string")
    return v
