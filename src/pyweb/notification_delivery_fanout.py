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
