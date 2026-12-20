"""Opt-in channel selection before dispatch; no implicit recipient consent."""
from dataclasses import dataclass
from .notification_delivery_fanout import fanout

@dataclass(frozen=True)
class DeliveryPlan:
    selected: tuple
    suppressed: tuple

def plan_delivery(requested, preferences, channels, *, mandatory=()):
    if len(channels)>32 or any(not isinstance(k,str) or not k or not callable(v) for k,v in channels.items()):
        raise ValueError("Invalid channels")
    if not isinstance(requested,(tuple,list)) or len(requested)>32:
        raise ValueError("Invalid requested channels")
    if not isinstance(mandatory,(tuple,list)) or len(mandatory)>32:
        raise ValueError("Invalid mandatory channels")
    names=tuple(dict.fromkeys(requested))
    if any(k not in channels for k in names) or not set(mandatory)<=set(names):
        raise ValueError("Unknown channel")
    if any(k not in channels or type(v) is not bool for k,v in preferences.items()):
        raise ValueError("Invalid preferences")
    selected=tuple(k for k in names if k in mandatory or preferences.get(k,False))
    return DeliveryPlan(selected,tuple(k for k in names if k not in selected))

def deliver_preferred(channels,recipient,message,requested,preferences,*,mandatory=()):
    plan=plan_delivery(requested,preferences,channels,mandatory=mandatory)
    return plan,fanout(channels,recipient,message,selected=plan.selected)
