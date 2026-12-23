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

def retry_delays(policy):
    if not isinstance(policy,RetryPolicy):raise TypeError('Retry policy required')
    return tuple(policy.delay(i) for i in range(1,policy.attempts))

def retry_total_wait(policy):
    return sum(retry_delays(policy))

def retry_start_offsets(policy):
    from itertools import accumulate
    return (0,*accumulate(retry_delays(policy)))

def retry_attempt_budget(policy,seconds,*,execution_seconds=0):
    if any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in (seconds,execution_seconds)):raise ValueError('Invalid time budget')
    return sum(offset+i*execution_seconds<=seconds for i,offset in enumerate(retry_start_offsets(policy),1))

def retry_fit_policy(policy,seconds,*,execution_seconds=0):
    from dataclasses import replace
    count=retry_attempt_budget(policy,seconds,execution_seconds=execution_seconds)
    if not count:raise ValueError('No attempt fits budget')
    return replace(policy,attempts=count)

def retry_exception_types(exceptions):
    if not isinstance(exceptions,tuple) or not exceptions or any(not isinstance(e,type) or not issubclass(e,Exception) for e in exceptions):raise ValueError('Invalid exception policy')
    return tuple(dict.fromkeys(exceptions))

def retry_decision(policy,attempt,error,*,retry_on=(OSError,)):
    if not isinstance(policy,RetryPolicy) or type(attempt) is not int or not 1<=attempt<=policy.attempts or not isinstance(error,Exception):raise ValueError('Invalid retry state')
    allowed=isinstance(error,retry_exception_types(retry_on)) and not policy.exhausted(attempt)
    return {'retry':allowed,'delay':policy.delay(attempt) if allowed else None}

def require_job_lease(context):
    if context.heartbeat() is not True:raise RuntimeError('Queue lease lost')
    return context

def run_deadline_retry(handler,payload,context,*,policy,deadline,clock,sleep,retry_on=(OSError,)):
    from .orm_tools import sync_call
    if not isinstance(policy,RetryPolicy) or not all(callable(v) for v in (handler,clock,sleep)) or type(deadline) not in (int,float) or not math.isfinite(deadline):raise ValueError('Invalid retry execution')
    exceptions=retry_exception_types(retry_on)
    for attempt in range(1,policy.attempts+1):
        now=clock()
        if type(now) not in (int,float) or not math.isfinite(now) or now>=deadline:raise TimeoutError('Retry deadline reached')
        require_job_lease(context)
        try:return sync_call(handler,payload)
        except exceptions:
            if policy.exhausted(attempt):raise
            delay=policy.delay(attempt);now=clock()
            if type(now) not in (int,float) or not math.isfinite(now) or now+delay>=deadline:raise TimeoutError('Retry deadline reached') from None
            require_job_lease(context);sync_call(sleep,delay)

def deadline_retry_handler(handler,*,policy,deadline,clock,sleep,retry_on=(OSError,)):
    if not callable(handler):raise TypeError('Handler required')
    retry_exception_types(retry_on)
    def invoke(payload,context):
        return run_deadline_retry(handler,payload,context,policy=policy,deadline=deadline,clock=clock,sleep=sleep,retry_on=retry_on)
    return invoke
