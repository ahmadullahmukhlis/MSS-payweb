import time
from dataclasses import dataclass

@dataclass(frozen=True)
class Deadline:
    expires_at:float
    def expired(self,now=None):
        return (time.time() if now is None else now)>=self.expires_at

class DeadlineHandler:
    def __init__(self,handler,*,clock=time.time):
        self.handler,self.clock=handler,clock
    def __call__(self,payload,*args):
        import math
        deadline=payload["expires_at"]
        if type(deadline) not in (int,float) or not math.isfinite(deadline): raise ValueError("Invalid deadline")
        if Deadline(deadline).expired(self.clock()): return {"skipped":"expired"}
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
