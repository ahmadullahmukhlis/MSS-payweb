import time
from math import isfinite
from dataclasses import dataclass

def _stamp(value):
    if type(value) not in (int,float) or not isfinite(value):raise ValueError("Invalid deadline time")
    return value

@dataclass(frozen=True)
class Deadline:
    expires_at:float
    def __post_init__(self):_stamp(self.expires_at)
    def expired(self,now=None):
        return _stamp(time.time() if now is None else now)>=self.expires_at

class DeadlineHandler:
    def __init__(self,handler,*,clock=time.time,on_expired=None):
        if not callable(handler) or not callable(clock) or (on_expired is not None and not callable(on_expired)):raise TypeError("Invalid deadline callbacks")
        self.handler,self.clock,self.on_expired=handler,clock,on_expired
    def __call__(self,payload,*args):
        if not isinstance(payload,dict) or not {"expires_at","data"}<=payload.keys():raise ValueError("Invalid deadline envelope")
        deadline=Deadline(payload["expires_at"])
        if deadline.expired(self.clock()):
            if self.on_expired is not None:self.on_expired(payload["data"],*args)
            return {"skipped":"expired"}
        return self.handler(payload["data"],*args)

def validate_timestamp(value):
    import math
    if type(value) not in (int,float) or not 0<=value<=253402300799 or not math.isfinite(value):raise ValueError("Invalid timestamp")
    return value

def deadline_after(seconds,*,clock=time.time):
    if type(seconds) is not int or not 1<=seconds<=86400:raise ValueError("Invalid duration")
    return Deadline(validate_timestamp(validate_timestamp(clock())+seconds))

def remaining_seconds(deadline,*,clock=time.time):
    return max(0,validate_timestamp(deadline.expires_at)-validate_timestamp(clock()))

def deadline_payload(data,deadline):
    return {"expires_at":validate_timestamp(deadline.expires_at),"data":data}

def parse_payload(payload):
    if not isinstance(payload,dict) or set(payload)!={"expires_at","data"}:raise ValueError("Invalid deadline envelope")
    return Deadline(validate_timestamp(payload["expires_at"])),payload["data"]

def require_live(deadline,*,clock=time.time):
    if remaining_seconds(deadline,clock=clock)==0:raise TimeoutError("Job expired")
    return deadline

def deadline_report(payload,*,clock=time.time):
    deadline,_=parse_payload(payload);remaining=remaining_seconds(deadline,clock=clock)
    return {"remaining":remaining,"expired":remaining==0}

def strict_deadline_handler(handler,*,clock=time.time):
    if not callable(handler) or not callable(clock):raise TypeError("Callbacks required")
    def run(payload,*args):
        deadline,data=parse_payload(payload);require_live(deadline,clock=clock)
        return handler(data,*args)
    return run

def dispatch_deadline(queue,name,data,deadline,*,delay=0,session=None,clock=time.time):
    if type(delay) is not int or delay<0 or delay>=remaining_seconds(deadline,clock=clock):raise ValueError("Job cannot start before deadline")
    return queue.dispatch(name,deadline_payload(data,deadline),delay=delay,session=session)

def deadline_batch_report(payloads,*,clock=time.time):
    from itertools import islice
    rows=tuple(islice(payloads,101))
    if len(rows)>100:raise ValueError("Too many jobs")
    now=validate_timestamp(clock());reports=tuple(deadline_report(p,clock=lambda:now) for p in rows)
    return {"count":len(rows),"expired":sum(r["expired"] for r in reports),"items":reports}

def deadline_minimum(*deadlines):
    if not 1<=len(deadlines)<=100 or any(not isinstance(d,Deadline) for d in deadlines): raise ValueError("Invalid deadlines")
    return Deadline(min(validate_timestamp(d.expires_at) for d in deadlines))

def deadline_child(parent,seconds,*,clock=time.time):
    return deadline_minimum(parent,deadline_after(seconds,clock=clock))

def deadline_delay_allowed(deadline,delay,*,clock=time.time):
    if type(delay) is not int or delay<0: raise ValueError("Invalid delay")
    return delay<remaining_seconds(deadline,clock=clock)

def deadline_require_runtime(deadline,seconds,*,clock=time.time):
    if type(seconds) not in (int,float) or not isfinite(seconds) or seconds<=0: raise ValueError("Invalid runtime")
    if remaining_seconds(deadline,clock=clock)<seconds: raise TimeoutError("Insufficient runtime")
    return deadline

def deadline_prepare_batch(entries,*,clock=time.time):
    from itertools import islice
    rows=tuple(islice(entries,101))
    if not 1<=len(rows)<=100: raise ValueError("Invalid batch")
    now=validate_timestamp(clock());result=[]
    for name,data,deadline,delay in rows:
        if not isinstance(name,str) or not name or not deadline_delay_allowed(deadline,delay,clock=lambda:now): raise ValueError("Invalid job deadline")
        result.append((name,deadline_payload(data,deadline),delay))
    return tuple(result)

def deadline_dispatch_batch(queue,entries,*,session=None,clock=time.time):
    rows=deadline_prepare_batch(entries,clock=clock)
    return tuple(queue.dispatch(name,payload,delay=delay,session=session) for name,payload,delay in rows)

def deadline_dispatch_atomic(queue,entries,*,session,clock=time.time):
    rows=deadline_prepare_batch(entries,clock=clock)
    if not session.in_transaction() or session.new or session.dirty or session.deleted: raise RuntimeError("Active clean transaction required")
    with session.begin_nested(): return tuple(queue.dispatch(name,payload,delay=delay,session=session) for name,payload,delay in rows)

def deadline_partition(payloads,*,clock=time.time):
    from itertools import islice
    rows=tuple(islice(payloads,101))
    if len(rows)>100: raise ValueError("Batch too large")
    now=validate_timestamp(clock());result={"live":[],"expired":[]}
    for row in rows:
        deadline,_=parse_payload(row)
        result["expired" if deadline.expired(now) else "live"].append(row)
    return {k:tuple(v) for k,v in result.items()}

def async_deadline_handler(handler,*,clock=time.time,on_expired=None):
    from inspect import isawaitable
    if not callable(handler) or not callable(clock) or (on_expired is not None and not callable(on_expired)): raise TypeError("Invalid callbacks")
    async def run(payload,*args):
        deadline,data=parse_payload(payload)
        if deadline.expired(validate_timestamp(clock())):
            if on_expired is not None:
                result=on_expired(data,*args)
                if isawaitable(result): await result
            return {"skipped":"expired"}
        result=handler(data,*args)
        return await result if isawaitable(result) else result
    return run

def async_deadline_timeout(handler,*,clock=time.time):
    import asyncio
    from inspect import iscoroutinefunction
    if not iscoroutinefunction(handler): raise TypeError("Expected async handler")
    async def run(payload,*args):
        deadline,data=parse_payload(payload)
        seconds=remaining_seconds(deadline,clock=clock)
        if seconds<=0: raise TimeoutError("Job expired")
        async with asyncio.timeout(seconds): return await handler(data,*args)
    return run
