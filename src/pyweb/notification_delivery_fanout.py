"""Explicit fan-out with per-channel outcomes."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Delivery:
    channel:str
    accepted:bool
    error_type:str|None=None

def fanout(channels,recipient,message,*,selected=None):
    channels=dict(channels)
    names=tuple(channels) if selected is None else tuple(dict.fromkeys(selected))
    if len(names)>32 or any(name not in channels or not callable(channels[name]) for name in names):
        raise ValueError("Invalid notification channels")
    results=[]
    for name in names:
        try:
            channels[name](recipient,message)
        except Exception as exc:
            results.append(Delivery(name,False,type(exc).__name__))
        else:
            results.append(Delivery(name,True))
    return tuple(results)
