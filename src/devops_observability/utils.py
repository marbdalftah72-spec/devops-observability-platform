"""Shared utilities: time, ids, statistics, formatting."""
from __future__ import annotations
import hashlib, math, re, statistics, time, uuid
from datetime import datetime, timezone

def now_ts() -> float: return time.time()
def iso(ts: float) -> str: return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
def parse_iso(s: str) -> float:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
def new_id(prefix: str = "") -> str:
    return f"{prefix}{uuid.uuid4().hex[:16]}" if prefix else uuid.uuid4().hex[:16]
def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "item"
def fingerprint(parts) -> str:
    return hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:20]
def mean(xs): return statistics.fmean(xs) if xs else 0.0
def median(xs): return statistics.median(xs) if xs else 0.0
def stdev(xs): return statistics.pstdev(xs) if len(xs) > 1 else 0.0
def percentile(xs, p: float) -> float:
    if not xs: return 0.0
    if not 0 <= p <= 100: raise ValueError("percentile must be 0..100")
    s = sorted(xs); k = (len(s)-1) * p/100; f = math.floor(k); c = math.ceil(k)
    if f == c: return float(s[int(k)])
    return float(s[f]*(c-k) + s[c]*(k-f))
def clamp(v, lo, hi): return max(lo, min(hi, v))
def rate(values_with_ts):
    """Per-second rate from (ts,value) counter samples, ignoring resets."""
    pts = sorted(values_with_ts)
    if len(pts) < 2: return 0.0
    dt = pts[-1][0]-pts[0][0]
    if dt <= 0: return 0.0
    total = 0.0
    for (_,a),(_,b) in zip(pts, pts[1:]):
        total += (b-a) if b >= a else b
    return total/dt
def human_duration(seconds: float) -> str:
    s = int(seconds)
    if s < 60: return f"{s}s"
    if s < 3600: return f"{s//60}m{s%60:02d}s"
    if s < 86400: return f"{s//3600}h{(s%3600)//60:02d}m"
    return f"{s//86400}d{(s%86400)//3600:02d}h"
def chunked(seq, n):
    if n <= 0: raise ValueError("chunk size must be positive")
    for i in range(0, len(seq), n): yield seq[i:i+n]
