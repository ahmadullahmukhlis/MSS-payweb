import asyncio
from dataclasses import dataclass
import math
import inspect

@dataclass(frozen=True)
class AsyncDelivery:
    channel:str
    accepted:bool
    error_type:str|None=None

def channel_registry(channels):
    if not isinstance(channels,dict) or not 1<=len(channels)<=32 or any(not isinstance(k,str) or not k or not callable(v) for k,v in channels.items()):raise ValueError("Invalid channels")
    return dict(channels)

def selected_channels(channels,selected=None):
    from itertools import islice
    if isinstance(selected,(str,bytes)):raise ValueError('Invalid channel selection')
    names=tuple(channels) if selected is None else tuple(islice(selected,33))
    if len(names)>32 or any(not isinstance(n,str) or n not in channels for n in names) or len(set(names))!=len(names):raise ValueError("Invalid channel selection")
    return names

def delivery_timeout(seconds):
    if type(seconds) not in (float,int) or not math.isfinite(seconds) or not 0<seconds<=300:raise ValueError("Invalid timeout")
    return float(seconds)

async def deliver_one(name,channel,recipient,message,*,seconds=15):
    timeout=delivery_timeout(seconds)
    try:
        timer=asyncio.timeout(timeout)
        async with timer:
            result=channel(recipient,message)
            if not inspect.isawaitable(result):raise TypeError("Async channel required")
            accepted=await result
        if timer.expired():return AsyncDelivery(name,False,"DeadlineOutcomeUnknown")
        return AsyncDelivery(name,accepted is True,None if accepted is True else "Rejected")
    except Exception as exc:
        return AsyncDelivery(name,False,type(exc).__name__)

async def async_fanout(channels,recipient,message,*,selected=None,seconds=15,concurrency=4,deadline=None):
    """Optional total deadline includes admission to the concurrency semaphore.

    A started channel cancelled at the deadline has unknown delivery outcome.
    Callbacks must cooperate with cancellation; retry only with an appropriate
    delivery idempotency policy.
    """
    registry=channel_registry(channels)
    names=selected_channels(registry,selected)
    delivery_timeout(seconds)
    if deadline is not None:deadline=delivery_timeout(deadline)
    if type(concurrency) is not int or not 1<=concurrency<=32:raise ValueError("Invalid concurrency")
    sem=asyncio.Semaphore(concurrency)
    started=set()
    results={}
    async def run(name):
        async with sem:
            started.add(name)
            results[name]=await deliver_one(name,registry[name],recipient,message,seconds=seconds)
    tasks={asyncio.create_task(run(n)):n for n in names}
    expired=set()
    if not tasks:return ()
    try:
        if deadline is None:
            await asyncio.gather(*tasks)
        else:
            done,pending=await asyncio.wait(tasks,timeout=deadline)
            expired={tasks[t] for t in pending}
            for task in done:task.result()
    finally:
        for task in tasks:
            if not task.done():task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
    return tuple(results[n] if n in results and n not in expired else AsyncDelivery(n,False,
        "DeadlineOutcomeUnknown" if n in started else "DeadlineNotStarted") for n in names)


def accepted(results):
    return tuple(r.channel for r in results if r.accepted)

def failed(results):
    return tuple(r.channel for r in results if not r.accepted)

def delivery_report(results):
    rows=tuple(results)
    return {"accepted":accepted(rows),"failed":failed(rows),"errors":{r.channel:r.error_type for r in rows if not r.accepted}}

async def async_retry(channels,recipient,message,previous,*,retry_errors,**options):
    names=tuple(r.channel for r in previous if not r.accepted and r.error_type in retry_errors)
    updates=await async_fanout(channels,recipient,message,selected=names,**options)
    by_name={r.channel:r for r in updates}
    return tuple(by_name.get(r.channel,r) for r in previous)

async def deliver_required(channels,recipient,message,*,required,**options):
    registry=channel_registry(channels)
    required=selected_channels(registry,required)
    selected=selected_channels(registry,options.pop("selected",None))
    if not set(required)<=set(selected):raise ValueError("Required channel not selected")
    results=await async_fanout(registry,recipient,message,selected=selected,**options)
    if not set(required)<=set(accepted(results)):raise RuntimeError("Required notification channel failed")
    return results


def checked_async_outcomes(results):
    from itertools import islice
    rows=tuple(islice(results,33))
    if len(rows)>32 or any(not isinstance(r,AsyncDelivery) or
        not isinstance(r.channel,str) or not 1<=len(r.channel)<=80 or
        type(r.accepted) is not bool or
        (r.error_type is not None if r.accepted else
         not isinstance(r.error_type,str) or not 1<=len(r.error_type)<=128)
        for r in rows):
        raise ValueError("Invalid delivery outcomes")
    if len({r.channel for r in rows})!=len(rows):
        raise ValueError("Duplicate delivery outcome")
    return rows


def async_retry_plan(previous,*,attempt,maximum_attempts=3,retry_errors=(),idempotent=()):
    """Unknown delivery outcomes require an explicit idempotency assurance.

    A declared idempotent channel must implement duplicate protection itself.
    """
    rows=checked_async_outcomes(previous)
    if type(attempt) is not int or type(maximum_attempts) is not int or not 1<=attempt<=maximum_attempts<=100:
        raise ValueError("Invalid retry budget")
    for values in (retry_errors,idempotent):
        if not isinstance(values,(tuple,list,set,frozenset)) or len(values)>32 or any(
            not isinstance(v,str) or not 1<=len(v)<=128 for v in values):
            raise ValueError("Invalid retry selection")
    if not set(idempotent)<={r.channel for r in rows}:
        raise ValueError("Unknown idempotent channel")
    retry=[];blocked={};terminal=[]
    for row in rows:
        if row.accepted:continue
        if attempt==maximum_attempts or row.error_type not in retry_errors:
            terminal.append(row.channel)
        elif row.error_type not in ("Rejected","DeadlineNotStarted") and row.channel not in idempotent:
            blocked[row.channel]="idempotency_required"
        else:retry.append(row.channel)
    return {"retry":tuple(retry),"blocked":blocked,"terminal":tuple(terminal)}


async def retry_async_checked(channels,recipient,message,previous,*,actor,authorize,
                              attempt,maximum_attempts=3,retry_errors=(),idempotent=(),**options):
    from starlette.concurrency import run_in_threadpool
    rows=checked_async_outcomes(previous)
    registry=channel_registry(channels)
    plan=async_retry_plan(rows,attempt=attempt,maximum_attempts=maximum_attempts,
                          retry_errors=retry_errors,idempotent=idempotent)
    names=selected_channels(registry,plan["retry"])
    if actor is None or not callable(authorize):raise PermissionError("Retry denied")
    # Complete policy preflight before initiating any channel side effect.
    for name in names:
        result=(await authorize(actor,recipient,name) if inspect.iscoroutinefunction(authorize)
                else await run_in_threadpool(authorize,actor,recipient,name))
        if inspect.isawaitable(result):result=await result
        if result is not True:raise PermissionError("Retry denied")
    updates=await async_fanout(registry,recipient,message,selected=names,**options)
    by_name={r.channel:r for r in updates}
    return {"outcomes":tuple(by_name.get(r.channel,r) for r in rows),"plan":plan}


async def authorized_async_fanout(channels,recipient,message,*,actor,authorize,selected=None,**options):
    """Authorize the entire channel selection before initiating delivery."""
    from starlette.concurrency import run_in_threadpool
    registry=channel_registry(channels)
    names=selected_channels(registry,selected)
    if actor is None or not callable(authorize):raise PermissionError("Delivery denied")
    for name in names:
        result=await authorize(actor,recipient,name) if inspect.iscoroutinefunction(authorize) else await run_in_threadpool(authorize,actor,recipient,name)
        if inspect.isawaitable(result):result=await result
        if result is not True:raise PermissionError("Delivery denied")
    return await async_fanout(registry,recipient,message,selected=names,**options)
