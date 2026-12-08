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
