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
