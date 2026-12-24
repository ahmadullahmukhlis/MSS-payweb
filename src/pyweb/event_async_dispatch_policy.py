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

def listener_dependencies(listeners,dependencies):
    rows=async_named_listener_inventory(listeners)
    if not isinstance(dependencies,dict) or not dependencies.keys()<=rows.keys():raise ValueError('Invalid dependency map')
    result={}
    for name in rows:
        deps=dependencies.get(name,())
        if not isinstance(deps,(list,tuple)) or len(set(deps))!=len(deps) or name in deps or not set(deps)<=rows.keys():raise ValueError('Invalid dependencies')
        result[name]=tuple(deps)
    return result

def listener_layers(listeners,dependencies):
    graph=listener_dependencies(listeners,dependencies);remaining=set(graph);done=set();layers=[]
    while remaining:
        ready=tuple(n for n in graph if n in remaining and set(graph[n])<=done)
        if not ready:raise ValueError('Cyclic listener dependency')
        layers.append(ready);done.update(ready);remaining.difference_update(ready)
    return tuple(layers)

def listener_timeout_policy(seconds):
    from math import isfinite
    if type(seconds) not in (int,float) or not isfinite(seconds) or not 0<seconds<=3600:raise ValueError('Invalid timeout')
    return seconds

async def invoke_timed_listener(listener,payload,seconds):
    from copy import deepcopy
    listener_timeout_policy(seconds)
    if not inspect.iscoroutinefunction(listener):raise TypeError('Timed listener must be async')
    return await asyncio.wait_for(listener(deepcopy(payload)),seconds)

async def dispatch_dependency_graph(listeners,payload,dependencies,*,concurrency=4,seconds=30):
    rows=async_named_listener_inventory(listeners);graph=listener_dependencies(rows,dependencies);layers=listener_layers(rows,graph);listener_timeout_policy(seconds)
    if type(concurrency) is not int or not 1<=concurrency<=100 or any(not inspect.iscoroutinefunction(fn) for fn in rows.values()):raise ValueError('Invalid async dispatch policy')
    results={};sem=asyncio.Semaphore(concurrency)
    async def run(name):
        async with sem:
            try:return {'status':'ok','value':await invoke_timed_listener(rows[name],payload,seconds)}
            except Exception as error:return {'status':'failed','error_type':type(error).__name__}
    for layer in layers:
        ready=[]
        for n in layer:
            if any(results[d]['status']!='ok' for d in graph[n]):results[n]={'status':'skipped'}
            else:ready.append(n)
        outcomes=await asyncio.gather(*(run(n) for n in ready));results.update(zip(ready,outcomes))
    return {n:results[n] for n in rows}

def dependency_dispatch_summary(results):
    from collections import Counter
    return dict(Counter(r['status'] for r in results.values()))

def dependency_dispatch_errors(results):
    return {k:r['error_type'] for k,r in results.items() if r['status']=='failed'}

def dependency_dispatch_values(results):
    return {k:r['value'] for k,r in results.items() if r['status']=='ok'}

def dependency_dispatch_require(results):
    if any(r['status']!='ok' for r in results.values()):raise RuntimeError('Dependency dispatch incomplete')
    return dependency_dispatch_values(results)

async def dispatch_graph_required(listeners,payload,dependencies,**options):
    return dependency_dispatch_require(await dispatch_dependency_graph(listeners,payload,dependencies,**options))


async def dispatch_graph_deadline(listeners,payload,dependencies,*,concurrency=4,seconds=30,
                                  listener_seconds=None):
    """Run independent async listeners as dependencies complete.

    Overall deadline distinguishes never-started work from unknown outcomes.
    Cancellation of a running listener cannot undo external side effects.
    Listeners must cooperate with cancellation and must not block the loop.
    """
    from copy import deepcopy
    rows=async_named_listener_inventory(listeners)
    graph=listener_dependencies(rows,dependencies)
    layers=listener_layers(rows,graph)
    listener_timeout_policy(seconds)
    if type(concurrency) is not int or not 1<=concurrency<=100 or any(
        not inspect.iscoroutinefunction(fn) for fn in rows.values()):
        raise ValueError("Invalid async dispatch policy")
    limits={} if listener_seconds is None else listener_seconds
    if not isinstance(limits,dict) or not limits.keys()<=rows.keys():
        raise ValueError("Invalid listener deadline inventory")
    limits={name:listener_timeout_policy(value) for name,value in limits.items()}
    loop=asyncio.get_running_loop()
    deadline=loop.time()+seconds
    remaining=set(rows)
    running={}
    started=set()
    results={}

    async def invoke(name):
        started.add(name)
        end=min(deadline,loop.time()+limits.get(name,seconds))
        timer=asyncio.timeout_at(end)
        try:
            async with timer:
                value=await rows[name](deepcopy(payload))
            if timer.expired() or loop.time()>=end:
                return {"status":"unknown","reason":"deadline"}
            return {"status":"ok","value":value}
        except TimeoutError as exc:
            if timer.expired() or loop.time()>=end:
                return {"status":"unknown","reason":"deadline"}
            return {"status":"failed","error_type":type(exc).__name__}
        except Exception as exc:
            return {"status":"failed","error_type":type(exc).__name__}

    try:
        while remaining or running:
            if loop.time()>=deadline:break
            # Propagate dependency failures before admitting independent work.
            for layer in layers:
                for name in layer:
                    if name in remaining and any(
                        dep in results and results[dep]["status"]!="ok" for dep in graph[name]):
                        results[name]={"status":"skipped","reason":"dependency"}
                        remaining.remove(name)
            for name in rows:
                if len(running)>=concurrency:break
                if name in remaining and all(dep in results for dep in graph[name]):
                    remaining.remove(name)
                    running[asyncio.create_task(invoke(name))]=name
            if not running:
                break
            done,_=await asyncio.wait(tuple(running),timeout=max(0,deadline-loop.time()),
                                       return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                name=running.pop(task)
                results[name]=({"status":"unknown","reason":"cancelled"} if task.cancelled()
                               else task.result())
            if not done:break
        for task,name in running.items():
            if task.done() and not task.cancelled():
                results[name]=task.result()
            else:
                results[name]=({"status":"unknown","reason":"deadline"} if name in started
                               else {"status":"not_started","reason":"deadline"})
        for name in remaining:
            results[name]={"status":"not_started","reason":"deadline"}
        return {name:results[name] for name in rows}
    finally:
        for task in running:
            if not task.done():task.cancel()
        if running:
            await asyncio.gather(*running,return_exceptions=True)
