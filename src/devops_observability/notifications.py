"""Notification routing: channels, severity routing, throttling, history."""
from __future__ import annotations
from .utils import now_ts, fingerprint
class MemoryChannel:
    def __init__(self,name): self.name=name; self.sent=[]
    def send(self,subject,body,severity="warning"):
        msg={"channel":self.name,"subject":subject,"body":body,"severity":severity,"ts":now_ts()}
        self.sent.append(msg); return msg
class CallableChannel:
    def __init__(self,name,fn): self.name=name; self.fn=fn; self.sent=[]
    def send(self,subject,body,severity="warning"):
        self.fn(subject,body,severity)
        msg={"channel":self.name,"subject":subject,"body":body,"severity":severity,"ts":now_ts()}
        self.sent.append(msg); return msg
class NotificationRouter:
    def __init__(self,throttle_seconds=0):
        self.channels={}; self.routes={}  # severity -> [channel names]
        self.throttle_seconds=throttle_seconds; self._last={}; self.history=[]
    def add_channel(self,channel): self.channels[channel.name]=channel; return channel
    def route(self,severity,channel_name):
        if channel_name not in self.channels: raise KeyError(f"unknown channel {channel_name!r}")
        self.routes.setdefault(severity,[]).append(channel_name)
    def notify(self,subject,body,severity="warning",ts=None):
        ts=now_ts() if ts is None else ts
        key=fingerprint([subject,severity])
        if self.throttle_seconds and ts-self._last.get(key,-1e18)<self.throttle_seconds:
            return {"sent":[],"throttled":True}
        self._last[key]=ts
        names=self.routes.get(severity) or self.routes.get("*") or list(self.channels)
        sent=[self.channels[n].send(subject,body,severity) for n in names if n in self.channels]
        self.history.extend(sent); return {"sent":sent,"throttled":False}
    def notify_alert(self,alert):
        return self.notify(f"[{alert.severity}] {alert.rule}",alert.message or alert.rule,alert.severity)
