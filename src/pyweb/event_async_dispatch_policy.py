import asyncio
import inspect

async def dispatch_async(listeners, payload, *, concurrency=4):
    if type(concurrency) is not int or not 1<=concurrency<=100: raise ValueError("Invalid concurrency")
    listeners=tuple(listeners)
    if any(not callable(fn) for fn in listeners): raise TypeError("Expected listeners")
    semaphore=asyncio.Semaphore(concurrency)
    async def invoke(fn):
        async with semaphore:
            result=fn(payload)
            return await result if inspect.isawaitable(result) else result
    return tuple(await asyncio.gather(*(invoke(fn) for fn in listeners),return_exceptions=True))

def validate_listeners(listeners,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid listener budget')
    rows=tuple(islice(listeners,maximum+1))
    if len(rows)>maximum or any(not callable(fn) for fn in rows): raise ValueError('Invalid listener inventory')
    return rows

async def dispatch_async_bounded(listeners,payload,*,concurrency=4,maximum=1000):
    return await dispatch_async(validate_listeners(listeners,maximum=maximum),payload,concurrency=concurrency)

def async_outcome_report(results):
    from itertools import islice
    rows=tuple(islice(results,10001))
    if len(rows)>10000: raise ValueError('Outcome budget exceeded')
    return {'results':tuple((i,v) for i,v in enumerate(rows) if not isinstance(v,BaseException)),'errors':{i:type(v).__name__ for i,v in enumerate(rows) if isinstance(v,BaseException)}}

async def dispatch_async_report(listeners,payload,**options):
    return async_outcome_report(await dispatch_async_bounded(listeners,payload,**options))

async def dispatch_async_required(listeners,payload,**options):
    rows=await dispatch_async_bounded(listeners,payload,**options)
    if any(isinstance(v,BaseException) for v in rows): raise RuntimeError('Event delivery failed')
    return rows

async def dispatch_async_sequential(listeners,payload,*,maximum=1000):
    return await dispatch_async_bounded(listeners,payload,concurrency=1,maximum=maximum)

async def dispatch_async_timeout(listeners,payload,*,seconds,concurrency=4,maximum=1000):
    import math
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=3600: raise ValueError('Invalid timeout')
    return await asyncio.wait_for(dispatch_async_bounded(listeners,payload,concurrency=concurrency,maximum=maximum),timeout=seconds)

async def dispatch_async_named(listeners,payload,**options):
    if not isinstance(listeners,dict) or len(listeners)>1000 or any(not isinstance(k,str) or not k for k in listeners): raise ValueError('Invalid named listeners')
    return dict(zip(listeners,await dispatch_async_bounded(listeners.values(),payload,**options),strict=True))

def async_failed_indices(results):
    return tuple(async_outcome_report(results)['errors'])

def async_success_count(results):
    return len(async_outcome_report(results)['results'])

def async_named_listener_inventory(listeners,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000 or not isinstance(listeners,dict) or len(listeners)>maximum or any(not isinstance(k,str) or not k or not callable(v) for k,v in listeners.items()):raise ValueError('Invalid listeners')
    return dict(listeners)

async def async_dispatch_isolated_named(listeners,payload,*,concurrency=4,maximum=1000):
    from copy import deepcopy
    rows=async_named_listener_inventory(listeners,maximum=maximum)
    def wrap(fn):
        def call(_):return fn(deepcopy(payload))
        return call
    return await dispatch_async_named({k:wrap(v) for k,v in rows.items()},None,concurrency=concurrency,maximum=maximum)

def async_named_outcome_report(results):
    if not isinstance(results,dict) or len(results)>10000 or any(not isinstance(k,str) or not k for k in results):raise ValueError('Invalid outcomes')
    return {'success':tuple(k for k,v in results.items() if not isinstance(v,BaseException)),'failed':{k:type(v).__name__ for k,v in results.items() if isinstance(v,BaseException)}}

def async_named_failure_plan(listeners,results,*,maximum=1000):
    rows=async_named_listener_inventory(listeners,maximum=maximum);report=async_named_outcome_report(results)
    if rows.keys()!=results.keys():raise ValueError('Outcome inventory mismatch')
    return {k:rows[k] for k in report['failed']}

async def async_named_retry(listeners,payload,results,*,confirmed=False,concurrency=4):
    if confirmed is not True:raise PermissionError('Retry not confirmed')
    plan=async_named_failure_plan(listeners,results)
    return {**results,**await async_dispatch_isolated_named(plan,payload,concurrency=concurrency)}

def async_named_require_success(results):
    report=async_named_outcome_report(results)
    if report['failed']:raise RuntimeError('Event delivery failed')
    return results

async def async_named_dispatch_required(listeners,payload,**options):
    return async_named_require_success(await async_dispatch_isolated_named(listeners,payload,**options))

def async_named_success_ratio(results):
    from fractions import Fraction
    report=async_named_outcome_report(results)
    return Fraction(len(report['success']),len(results)) if results else None

def async_named_require_ratio(results,minimum):
    if type(minimum) not in (int,float) or not 0<=minimum<=1:raise ValueError('Invalid ratio')
    ratio=async_named_success_ratio(results)
    if ratio is None or ratio<minimum:raise RuntimeError('Delivery ratio too low')
    return results

async def async_named_dispatch_report(listeners,payload,**options):
    return async_named_outcome_report(await async_dispatch_isolated_named(listeners,payload,**options))
