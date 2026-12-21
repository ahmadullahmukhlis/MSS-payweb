from dataclasses import dataclass
@dataclass(frozen=True)
class ListenerOutcome:
    name:str
    succeeded:bool
    error_type:str|None=None

def dispatch_report(listeners,payload):
    from itertools import islice
    from .orm_tools import sync_call
    listeners=tuple(islice(listeners,1001))
    if len(listeners)>1000:raise ValueError('Too many listeners')
    for name,listener in listeners:
        if not isinstance(name,str) or not name or not callable(listener):raise ValueError('Invalid listener')
    outcomes=[]
    for name,listener in listeners:
        if not isinstance(name,str) or not name or not callable(listener): raise ValueError("Invalid listener")
        try: sync_call(listener,payload)
        except Exception as exc: outcomes.append(ListenerOutcome(name,False,type(exc).__name__))
        else: outcomes.append(ListenerOutcome(name,True))
    return tuple(outcomes)

def validate_outcomes(rows):
    from itertools import islice
    rows=tuple(islice(rows,1001))
    if len(rows)>1000 or any(not isinstance(r,ListenerOutcome) or not isinstance(r.name,str) or not r.name or type(r.succeeded) is not bool or (r.error_type is not None and (not isinstance(r.error_type,str) or not r.error_type.isidentifier())) or r.succeeded and r.error_type is not None for r in rows): raise ValueError('Invalid outcomes')
    return rows

def successful_listeners(rows):
    return tuple(r.name for r in validate_outcomes(rows) if r.succeeded)

def failed_listeners(rows):
    return tuple(r.name for r in validate_outcomes(rows) if not r.succeeded)

def error_counts(rows):
    from collections import Counter
    return dict(Counter(r.error_type for r in validate_outcomes(rows) if not r.succeeded))

def outcome_summary(rows):
    rows=validate_outcomes(rows);success=sum(r.succeeded for r in rows)
    return {'total':len(rows),'succeeded':success,'failed':len(rows)-success,'error_types':error_counts(rows)}

def require_success(rows):
    rows=validate_outcomes(rows)
    if any(not r.succeeded for r in rows): raise RuntimeError('Listener dispatch incomplete')
    return rows

def select_outcomes(rows,names):
    if not isinstance(names,(list,tuple)) or len(names)>1000 or any(not isinstance(n,str) for n in names): raise ValueError('Invalid listener selection')
    return tuple(r for r in validate_outcomes(rows) if r.name in names)

def outcome_documents(rows):
    return tuple({'name':r.name,'succeeded':r.succeeded,'error_type':r.error_type} for r in validate_outcomes(rows))

def retry_failed(listeners,payload,previous):
    if not isinstance(listeners,dict) or len(listeners)>1000: raise ValueError('Invalid listener inventory')
    names=failed_listeners(previous)
    if len(set(names))!=len(names) or not set(names)<=listeners.keys(): raise ValueError('Invalid retry selection')
    return dispatch_report(((n,listeners[n]) for n in names),payload)

def merge_retry_outcomes(previous,retried):
    previous=validate_outcomes(previous);retried=validate_outcomes(retried)
    by_name={r.name:r for r in previous}
    if len(by_name)!=len(previous) or len({r.name for r in retried})!=len(retried) or any(r.name not in by_name or by_name[r.name].succeeded for r in retried): raise ValueError('Invalid retry outcomes')
    by_name.update({r.name:r for r in retried});return tuple(by_name.values())
