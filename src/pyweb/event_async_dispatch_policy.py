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
