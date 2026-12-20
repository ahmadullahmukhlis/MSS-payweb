"""Explicit fan-out with per-channel outcomes."""
from dataclasses import dataclass
from itertools import islice
@dataclass(frozen=True)
class Delivery:
    channel:str
    accepted:bool
    error_type:str|None=None
def fanout(channels,recipient,message,*,selected=None):
    if not isinstance(channels,dict) or len(channels)>32 or any(not isinstance(k,str) or not 1<=len(k)<=80 for k in channels): raise ValueError("Invalid channel registry")
    channels=dict(channels)
    if isinstance(selected,str): raise ValueError("Expected channel inventory")
    raw=list(channels) if selected is None else list(islice(selected,65))
    if len(raw)>64 or any(not isinstance(n,str) or n not in channels or not callable(channels[n]) for n in raw): raise ValueError("Invalid notification channels")
    names=tuple(dict.fromkeys(raw))
    results=[]
    for name in names:
        try: result=channels[name](recipient,message)
        except Exception as exc: results.append(Delivery(name,False,type(exc).__name__))
        else: results.append(Delivery(name,False,"Rejected") if result is False else Delivery(name,True))
    return tuple(results)

def delivery_names(results):
    return tuple(result.channel for result in results)

def accepted_channels(results):
    return tuple(result.channel for result in results if result.accepted)

def failed_channels(results):
    return tuple(result.channel for result in results if not result.accepted)

def delivery_counts(results):
    results=tuple(results)
    return {"total":len(results),"accepted":len(accepted_channels(results)),"failed":len(failed_channels(results))}

def failure_types(results):
    return {r.channel:r.error_type for r in results if not r.accepted}

def all_accepted(results):
    results=tuple(results)
    return bool(results) and all(r.accepted for r in results)

def require_delivery(results,*required):
    if not set(required)<=set(accepted_channels(results)):raise RuntimeError("Required channel was not accepted")
    return True

def retry_failed(channels,recipient,message,previous,*,selected):
    failed=set(failed_channels(previous))
    if not isinstance(selected,(list,tuple)) or not set(selected)<=failed:raise ValueError("Retry must select failed channels")
    return fanout(channels,recipient,message,selected=selected)

def merge_attempts(previous,current):
    result={r.channel:r for r in previous}
    for r in current:
        if r.channel not in result or result[r.channel].accepted:raise ValueError("Unexpected retry outcome")
        result[r.channel]=r
    return tuple(result.values())

def delivery_report(results):
    results=tuple(results)
    return {**delivery_counts(results),"accepted_channels":accepted_channels(results),"failed_channels":failed_channels(results),"errors":failure_types(results)}
