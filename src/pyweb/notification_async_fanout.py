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
        async with asyncio.timeout(timeout):
            result=channel(recipient,message)
            if not inspect.isawaitable(result):raise TypeError("Async channel required")
            accepted=await result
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
    tasks=[asyncio.create_task(run(n)) for n in names]
    if not tasks:return ()
    try:
        if deadline is None:
            await asyncio.gather(*tasks)
        else:
            done,_=await asyncio.wait(tasks,timeout=deadline)
            for task in done:task.result()
    finally:
        for task in tasks:
            if not task.done():task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
    return tuple(results.get(n,AsyncDelivery(n,False,
        "DeadlineOutcomeUnknown" if n in started else "DeadlineNotStarted")) for n in names)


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
    required=selected_channels(channel_registry(channels),required)
    results=await async_fanout(channels,recipient,message,**options)
    if not set(required)<=set(accepted(results)):raise RuntimeError("Required notification channel failed")
    return results
