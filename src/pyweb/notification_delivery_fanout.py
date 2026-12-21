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


def delivery_inventory(results):
    rows=tuple(islice(results,33))
    if len(rows)>32 or any(not isinstance(v,Delivery) or not isinstance(v.channel,str) or not v.channel or type(v.accepted) is not bool or v.accepted and v.error_type is not None or not v.accepted and not isinstance(v.error_type,str) for v in rows) or len({v.channel for v in rows})!=len(rows): raise ValueError('Invalid outcomes')
    return rows


def delivery_documents(results):
    return tuple({'channel':v.channel,'accepted':v.accepted,'error_type':v.error_type} for v in delivery_inventory(results))


def delivery_from_documents(rows):
    if not isinstance(rows,(tuple,list)) or len(rows)>32 or any(not isinstance(v,dict) or set(v)!={'channel','accepted','error_type'} for v in rows): raise ValueError('Invalid documents')
    return delivery_inventory(Delivery(**v) for v in rows)


def delivery_acceptance_ratio(results):
    rows=delivery_inventory(results)
    return sum(v.accepted for v in rows)/len(rows) if rows else None


def delivery_failed_by_type(results,error_types):
    if not isinstance(error_types,(tuple,list,set,frozenset)): raise ValueError('Invalid error selection')
    return tuple(v.channel for v in delivery_inventory(results) if not v.accepted and v.error_type in error_types)


def delivery_retry_plan(results,*,attempt,maximum_attempts=3,retry_types=()):
    if type(attempt) is not int or type(maximum_attempts) is not int or not 1<=attempt<=maximum_attempts<=100: raise ValueError('Invalid attempt policy')
    rows=delivery_inventory(results);selected=delivery_failed_by_type(rows,retry_types) if attempt<maximum_attempts else ()
    return {'retry':selected,'terminal':tuple(v.channel for v in rows if not v.accepted and v.channel not in selected)}


def delivery_merge_checked(previous,current):
    return delivery_inventory(merge_attempts(delivery_inventory(previous),delivery_inventory(current)))


def delivery_retry_selected(channels,recipient,message,previous,*,attempt,maximum_attempts=3,retry_types=()):
    rows=delivery_inventory(previous);plan=delivery_retry_plan(rows,attempt=attempt,maximum_attempts=maximum_attempts,retry_types=retry_types)
    return delivery_merge_checked(rows,fanout(channels,recipient,message,selected=plan['retry']))


def delivery_required_status(results,required):
    rows=delivery_inventory(results)
    if not isinstance(required,(tuple,list)) or len(required)>32 or any(not isinstance(k,str) for k in required): raise ValueError('Invalid required channels')
    missing=tuple(k for k in dict.fromkeys(required) if k not in accepted_channels(rows))
    return {'complete':not missing,'missing':missing}


def delivery_report_checked(results):
    rows=delivery_inventory(results)
    return {**delivery_report(rows),'acceptance_ratio':delivery_acceptance_ratio(rows)}
