from dataclasses import dataclass
from collections.abc import Mapping

@dataclass(frozen=True)
class Outcome:
    name:str
    succeeded:bool
    error_type:str|None=None
    observer_error_type:str|None=None

def run_callbacks(callbacks,*,on_failure=None,isolate_observer=False):
    from .orm_tools import sync_call
    if not isinstance(callbacks,Mapping) or len(callbacks)>1000 or (on_failure is not None and not callable(on_failure)) or type(isolate_observer) is not bool:raise ValueError("Invalid callbacks")
    entries=tuple(callbacks.items())
    if any(not isinstance(k,str) or not 1<=len(k)<=200 or not callable(fn) for k,fn in entries):raise ValueError("Invalid callbacks")
    outcomes=[]
    for name,callback in entries:
        try:sync_call(callback)
        except Exception as exc:
            observer_error=None
            if on_failure is not None:
                try:sync_call(on_failure,name,exc)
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
    from .orm_tools import sync_call
    if on_failure is not None and not callable(on_failure):raise TypeError("Invalid failure hook")
    results=[];hook_failures=[]
    for name,fn in validate_callbacks(callbacks):
        try:sync_call(fn)
        except Exception as exc:
            results.append(Outcome(name,False,type(exc).__name__))
            if on_failure is not None:
                try:sync_call(on_failure,name,exc)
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

async def async_invoke_callback(callback,*args):
    import inspect
    if not callable(callback): raise TypeError('Expected callback')
    result=callback(*args)
    return await result if inspect.isawaitable(result) else result

async def run_async_isolated(callbacks,*,on_failure=None):
    if on_failure is not None and not callable(on_failure): raise TypeError('Invalid failure hook')
    outcomes=[];hook_failures=[]
    for name,fn in validate_callbacks(callbacks):
        try: await async_invoke_callback(fn)
        except Exception as exc:
            outcomes.append(Outcome(name,False,type(exc).__name__))
            if on_failure is not None:
                try: await async_invoke_callback(on_failure,name,exc)
                except Exception as hook: hook_failures.append({'name':name,'error_type':type(hook).__name__})
        else: outcomes.append(Outcome(name,True))
    return {'outcomes':tuple(outcomes),'hook_failures':tuple(hook_failures)}

async def run_async_selected(callbacks,names,*,on_failure=None):
    return await run_async_isolated(select_callbacks(callbacks,names),on_failure=on_failure)

async def retry_async_failed(callbacks,result,*,confirmed=False,on_failure=None):
    if confirmed is not True: raise PermissionError('Retry not confirmed')
    names=failed_names(result)
    return await run_async_selected(callbacks,names,on_failure=on_failure) if names else {'outcomes':(),'hook_failures':()}

async def async_callback_report(callbacks,**options):
    return execution_report(await run_async_isolated(callbacks,**options))

async def async_require_success(callbacks,**options):
    return require_successful(await run_async_isolated(callbacks,**options))

def outcome_index(result):
    rows=result['outcomes']
    if not isinstance(rows,(tuple,list)) or len(rows)>1000 or any(not isinstance(v,Outcome) for v in rows) or len({v.name for v in rows})!=len(rows): raise ValueError('Invalid outcome inventory')
    return {v.name:v for v in rows}

def outcome_changes(before,after):
    a,b=map(outcome_index,(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def outcome_require_names(result,names):
    if not isinstance(names,(list,tuple)) or len(names)>1000 or any(not isinstance(v,str) for v in names): raise ValueError('Invalid names')
    rows=outcome_index(result)
    if not set(names)<=rows.keys(): raise ValueError('Missing outcomes')
    return tuple(rows[k] for k in dict.fromkeys(names))

def outcome_success_ratio(result):
    from fractions import Fraction
    rows=outcome_index(result)
    return Fraction(sum(v.succeeded for v in rows.values()),len(rows)) if rows else None

def callback_retry_merge(previous,retried):
    a,b=map(outcome_index,(previous,retried))
    if any(k not in a or a[k].succeeded for k in b):raise ValueError('Invalid retry')
    return {'outcomes':tuple(b.get(k,v) for k,v in a.items()),'hook_failures':(*previous['hook_failures'],*retried['hook_failures'])}

def callback_retry_progress(previous,retried):
    result=callback_retry_merge(previous,retried)
    return {'recovered':tuple(k for k in failed_names(previous) if k in successful_names(result)),'remaining':failed_names(result)}

def callback_retry_budget(result,maximum):
    if type(maximum) is not int or not 0<=maximum<=1000:raise ValueError('Invalid budget')
    names=failed_names(result)
    if len(names)>maximum:raise ValueError('Retry budget exceeded')
    return names

def callback_retry_authorized(callbacks,result,*,actor,authorize,maximum=1000):
    from .orm_tools import sync_call
    names=callback_retry_budget(result,maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in names):raise PermissionError('Retry denied')
    return callback_retry_merge(result,retry_failed(callbacks,result,confirmed=True))

def callback_outcome_document(result):
    from dataclasses import asdict
    return {'outcomes':tuple(asdict(v) for v in outcome_index(result).values()),'hook_failures':tuple(dict(v) for v in result['hook_failures'])}

def callback_outcome_restore(document):
    if not isinstance(document,dict) or set(document)!={'outcomes','hook_failures'} or not isinstance(document['outcomes'],(list,tuple)) or len(document['outcomes'])>1000:raise ValueError('Invalid document')
    result={'outcomes':tuple(Outcome(**v) for v in document['outcomes']),'hook_failures':tuple(document['hook_failures'])}
    outcome_index(result)
    if any(type(v.succeeded) is not bool or not isinstance(v.name,str) or not v.name for v in result['outcomes']):raise ValueError('Invalid outcome')
    return result

def callback_outcome_digest(result):
    import json,hashlib
    return hashlib.sha256(json.dumps(callback_outcome_document(result),sort_keys=True).encode()).hexdigest()

def callback_require_digest(result,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(callback_outcome_digest(result),digest):raise ValueError('Outcome mismatch')
    return result

def callback_require_ratio(result,minimum):
    from fractions import Fraction
    if type(minimum) not in (int,float) or not 0<=minimum<=1:raise ValueError('Invalid ratio')
    ratio=outcome_success_ratio(result)
    if ratio is None or ratio<Fraction(str(minimum)):raise RuntimeError('Success ratio too low')
    return result

def callback_retry_report(previous,retried):
    result=callback_retry_merge(previous,retried)
    return {**execution_report(result),**callback_retry_progress(previous,retried)}



async def run_async_bounded(callbacks,*,concurrency=4,deadline=60,callback_timeout=15):
    """Run trusted asynchronous callbacks with bounded concurrency and deadlines.

    Pending work is cancelled and drained before returning. A started callback
    whose deadline expires may already have performed side effects. Callbacks
    must cooperate with cancellation and must not block the event loop.
    """
    import asyncio,inspect,math
    if type(concurrency) is not int or not 1<=concurrency<=64:
        raise ValueError("Invalid callback concurrency")
    for value in (deadline,callback_timeout):
        if type(value) not in (int,float) or not math.isfinite(value) or not 0<value<=3600:
            raise ValueError("Invalid callback deadline")
    entries=validate_callbacks(callbacks)
    permits=asyncio.Semaphore(concurrency)
    started=set()
    results={}
    async def invoke(name,callback):
        async with permits:
            started.add(name)
            timer=asyncio.timeout(callback_timeout)
            try:
                async with timer:
                    value=callback()
                    if not inspect.isawaitable(value):raise TypeError("Expected asynchronous callback")
                    await value
                if timer.expired():
                    results[name]=Outcome(name,False,"CallbackDeadlineExceeded")
                else:
                    results[name]=Outcome(name,True)
            except TimeoutError as exc:
                results[name]=Outcome(name,False,"CallbackDeadlineExceeded" if timer.expired() else type(exc).__name__)
            except Exception as exc:
                results[name]=Outcome(name,False,type(exc).__name__)
    tasks=[asyncio.create_task(invoke(name,callback)) for name,callback in entries]
    try:
        done,_=await asyncio.wait(tasks,timeout=deadline)
        for task in done:task.result()
    finally:
        for task in tasks:
            if not task.done():task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
    return {"outcomes":tuple(results.get(name,Outcome(name,False,
                "BatchDeadlineOutcomeUnknown" if name in started else "BatchDeadlineNotStarted"))
                for name,_ in entries),"hook_failures":()}


async def callback_retry_async_authorized(callbacks,result,*,actor,authorize,maximum=1000):
    """Authorize every failed callback before retrying any of them."""
    from inspect import isawaitable
    if actor is None or not callable(authorize):
        raise PermissionError("Retry denied")
    if type(maximum) is not int or not 1<=maximum<=1000:
        raise ValueError("Invalid retry budget")
    names=failed_names(result)
    if len(names)>maximum:
        raise ValueError("Retry budget exceeded")
    if not names:
        return {"outcomes":(),"hook_failures":()}
    selected=select_callbacks(callbacks,names)
    for name in names:
        decision=authorize(actor,name)
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Retry denied")
    return await run_async_isolated(selected)
