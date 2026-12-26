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

def outcome_by_name(rows):
    rows=validate_outcomes(rows)
    result={r.name:r for r in rows}
    if len(result)!=len(rows): raise ValueError('Duplicate listener outcomes')
    return result

def outcome_for(rows,name):
    return outcome_by_name(rows)[name]

def outcome_success_count(rows):
    return len(successful_listeners(rows))

def outcome_failure_count(rows):
    return len(failed_listeners(rows))

def outcome_success_ratio(rows):
    from fractions import Fraction
    rows=validate_outcomes(rows)
    return Fraction(outcome_success_count(rows),len(rows)) if rows else None

def outcome_require_inventory(rows,names):
    if not isinstance(names,(list,tuple)) or len(names)>1000 or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names): raise ValueError('Invalid listener inventory')
    indexed=outcome_by_name(rows)
    if set(indexed)!=set(names): raise ValueError('Outcome inventory mismatch')
    return tuple(indexed[n] for n in names)

def outcome_require_failure_budget(rows,maximum):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid failure budget')
    rows=validate_outcomes(rows)
    if outcome_failure_count(rows)>maximum: raise RuntimeError('Failure budget exceeded')
    return rows

def outcome_select_error(rows,error_type):
    if not isinstance(error_type,str) or not error_type.isidentifier(): raise ValueError('Invalid error type')
    return tuple(r for r in validate_outcomes(rows) if not r.succeeded and r.error_type==error_type)

def outcome_pending_names(rows,names):
    if not isinstance(names,(tuple,list)) or len(names)>1000 or any(not isinstance(n,str) or not n for n in names): raise ValueError('Invalid names')
    indexed=outcome_by_name(rows)
    return tuple(n for n in dict.fromkeys(names) if n not in indexed)

def outcome_retry_report(listeners,payload,previous):
    previous=validate_outcomes(previous)
    retried=retry_failed(listeners,payload,previous);merged=merge_retry_outcomes(previous,retried)
    return {'retried':retried,'outcomes':merged,'summary':outcome_summary(merged)}


async def async_dispatch_report(listeners,payload):
    """Dispatch in registration order; isolate ordinary listener failures."""
    from itertools import islice
    from inspect import isawaitable
    rows=tuple(islice(listeners,1001))
    if len(rows)>1000:raise ValueError("Too many listeners")
    seen=set()
    for name,listener in rows:
        if not isinstance(name,str) or not name or name in seen or not callable(listener):
            raise ValueError("Invalid or duplicate listener")
        seen.add(name)
    outcomes=[]
    for name,listener in rows:
        try:
            result=listener(payload)
            if isawaitable(result):await result
        except Exception as exc:
            outcomes.append(ListenerOutcome(name,False,type(exc).__name__))
        else:
            outcomes.append(ListenerOutcome(name,True))
    return tuple(outcomes)


async def async_outcome_retry_report(listeners,payload,previous):
    previous=validate_outcomes(previous)
    outcome_by_name(previous)
    if not isinstance(listeners,dict) or len(listeners)>1000:
        raise ValueError("Invalid listener inventory")
    names=failed_listeners(previous)
    if not set(names)<=listeners.keys():
        raise ValueError("Invalid retry selection")
    retried=await async_dispatch_report(((n,listeners[n]) for n in names),payload)
    merged=merge_retry_outcomes(previous,retried)
    return {"retried":retried,"outcomes":merged,"summary":outcome_summary(merged)}
