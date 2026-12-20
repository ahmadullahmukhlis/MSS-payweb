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

def validate_callbacks(callbacks):
    if not isinstance(callbacks,dict) or not 1<=len(callbacks)<=1000 or any(not isinstance(k,str) or not 1<=len(k)<=160 or not callable(fn) for k,fn in callbacks.items()):raise ValueError("Invalid callbacks")
    return tuple(callbacks.items())

def run_isolated(callbacks,*,on_failure=None):
    if on_failure is not None and not callable(on_failure):raise TypeError("Invalid failure hook")
    results=[];hook_failures=[]
    for name,fn in validate_callbacks(callbacks):
        try:fn()
        except Exception as exc:
            results.append(Outcome(name,False,type(exc).__name__))
            if on_failure is not None:
                try:on_failure(name,exc)
                except Exception as hook:hook_failures.append({"name":name,"error_type":type(hook).__name__})
        else:results.append(Outcome(name,True))
    return {"outcomes":tuple(results),"hook_failures":tuple(hook_failures)}

def successful_names(result):
    return tuple(r.name for r in result["outcomes"] if r.succeeded)

def failed_names(result):
    return tuple(r.name for r in result["outcomes"] if not r.succeeded)

def failure_types(result):
    from collections import Counter
    return dict(Counter(r.error_type for r in result["outcomes"] if not r.succeeded))

def execution_report(result):
    return {"count":len(result["outcomes"]),"successful":successful_names(result),"failed":failed_names(result),"errors":failure_types(result),"hook_failures":len(result["hook_failures"])}

def require_successful(result):
    report=execution_report(result)
    if report["failed"] or report["hook_failures"]:raise RuntimeError("Scheduled callbacks failed")
    return report

def select_callbacks(callbacks,names):
    validate_callbacks(callbacks)
    if not isinstance(names,(tuple,list)) or not 1<=len(names)<=1000 or any(not isinstance(n,str) or n not in callbacks for n in names) or len(set(names))!=len(names):raise ValueError("Invalid selection")
    return {n:callbacks[n] for n in names}

def retry_failed(callbacks,result,*,confirmed=False,on_failure=None):
    if confirmed is not True:raise PermissionError("Retry not confirmed")
    names=failed_names(result)
    if not names:return {"outcomes":(),"hook_failures":()}
    return run_isolated(select_callbacks(callbacks,names),on_failure=on_failure)

def run_selected(callbacks,names,*,on_failure=None):
    return run_isolated(select_callbacks(callbacks,names),on_failure=on_failure)
