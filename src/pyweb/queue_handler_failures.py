from dataclasses import dataclass
import math

@dataclass(frozen=True)
class RetryPolicy:
    attempts:int=3
    base:float=1
    cap:float=60
    def __post_init__(self):
        if type(self.attempts) is not int or not 1<=self.attempts<=100 or not math.isfinite(self.base) or not math.isfinite(self.cap) or not 0<self.base<=self.cap:
            raise ValueError("Invalid retry policy")
    def delay(self,attempt):
        if type(attempt) is not int or not 1<=attempt<=self.attempts: raise ValueError("Invalid attempt")
        return min(self.cap,self.base*2**(attempt-1))
    def exhausted(self,attempt):
        return attempt>=self.attempts

class RetryableHandler:
    def __init__(self,handler,policy=RetryPolicy(),*,retry_on=(OSError,),sleep=None):
        import time
        if not callable(handler) or not isinstance(policy,RetryPolicy) or (sleep is not None and not callable(sleep)):
            raise ValueError("Invalid retry handler")
        if not isinstance(retry_on,tuple) or not retry_on or any(not isinstance(exc,type) or not issubclass(exc,Exception) for exc in retry_on):
            raise ValueError("Invalid retry exception policy")
        self.handler,self.policy,self.retry_on,self.sleep=handler,policy,retry_on,time.sleep if sleep is None else sleep
    def __call__(self,payload,context):
        for attempt in range(1,self.policy.attempts+1):
            try: return self.handler(payload)
            except self.retry_on:
                if self.policy.exhausted(attempt): raise
                if not context.heartbeat(): raise RuntimeError("Queue lease lost")
                self.sleep(self.policy.delay(attempt))
                if not context.heartbeat(): raise RuntimeError("Queue lease lost")
