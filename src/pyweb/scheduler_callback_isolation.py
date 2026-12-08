from dataclasses import dataclass

@dataclass(frozen=True)
class Outcome:
    name:str
    succeeded:bool
    error_type:str|None=None

def run_callbacks(callbacks,*,on_failure=None):
    entries=tuple(callbacks.items())
    if len(entries)>1000 or any(not isinstance(k,str) or not callable(fn) for k,fn in entries):raise ValueError("Invalid callbacks")
    outcomes=[]
    for name,callback in entries:
        try:callback()
        except Exception as exc:
            outcomes.append(Outcome(name,False,type(exc).__name__))
            if on_failure is not None:on_failure(name,exc)
        else:outcomes.append(Outcome(name,True))
    return outcomes
