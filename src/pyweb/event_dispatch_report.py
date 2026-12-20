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
