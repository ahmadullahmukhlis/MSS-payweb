from dataclasses import dataclass
from collections.abc import Mapping

@dataclass(frozen=True)
class Outcome:
    name:str
    succeeded:bool
    error_type:str|None=None
    observer_error_type:str|None=None

def run_callbacks(callbacks,*,on_failure=None,isolate_observer=False):
    if not isinstance(callbacks,Mapping) or len(callbacks)>1000 or (on_failure is not None and not callable(on_failure)) or type(isolate_observer) is not bool:raise ValueError("Invalid callbacks")
    entries=tuple(callbacks.items())
    if any(not isinstance(k,str) or not 1<=len(k)<=200 or not callable(fn) for k,fn in entries):raise ValueError("Invalid callbacks")
    outcomes=[]
    for name,callback in entries:
        try:callback()
        except Exception as exc:
            observer_error=None
            if on_failure is not None:
                try:on_failure(name,exc)
                except Exception as observer:
                    if not isolate_observer:raise
                    observer_error=type(observer).__name__
            outcomes.append(Outcome(name,False,type(exc).__name__,observer_error))
        else:outcomes.append(Outcome(name,True))
    return outcomes
