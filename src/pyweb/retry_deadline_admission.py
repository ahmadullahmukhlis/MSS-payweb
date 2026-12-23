"""Compute retry decisions without sleeping or issuing requests."""
from dataclasses import dataclass
from math import isfinite
from .retry_scheduling import exponential_delay, retryable_status

@dataclass(frozen=True)
class RetryDecision:
    delay: float | None
    reason: str

def retry_decision(*, attempt, maximum_attempts, elapsed, budget, base, cap,
                   status, idempotent, retry_after=None, minimum_attempt_time=0):
    for value in (elapsed, budget, base, cap, minimum_attempt_time):
        if type(value) not in (int, float) or not isfinite(value) or value < 0:
            raise ValueError("Invalid retry timing")
    if type(attempt) is not int or type(maximum_attempts) is not int or not 1 <= attempt <= maximum_attempts <= 10000:
        raise ValueError("Invalid attempt inventory")
    if base > cap or type(idempotent) is not bool or type(status) is not int or not 100 <= status <= 599:
        raise ValueError("Invalid retry policy")
    if retry_after is not None:
        if type(retry_after) not in (int,float) or not isfinite(retry_after) or retry_after < 0:
            raise ValueError("Invalid Retry-After")
    if not idempotent:
        return RetryDecision(None, "non_idempotent")
    if not retryable_status(status):
        return RetryDecision(None, "status")
    if attempt == maximum_attempts:
        return RetryDecision(None, "attempt_limit")
    delay = exponential_delay(attempt, base, cap)
    if retry_after is not None:
        delay = max(delay, retry_after)
        if delay > cap:
            return RetryDecision(None, "server_delay_exceeds_cap")
    if elapsed + delay + minimum_attempt_time > budget:
        return RetryDecision(None, "deadline")
    return RetryDecision(delay, "retry")

def retry_remaining(started,now,budget):
    if any(type(v) not in (int,float) or not isfinite(v) for v in (started,now,budget)) or now<started or budget<0: raise ValueError('Invalid deadline')
    return max(0,budget-(now-started))

def retry_policy(*,maximum_attempts=3,budget=30,base=1,cap=5,minimum_attempt_time=0,idempotent=False):
    options=locals().copy()
    retry_decision(attempt=1,elapsed=0,status=503,**options)
    return options

def retry_admit(policy,attempt,started,now,status,*,retry_after=None):
    remaining=retry_remaining(started,now,policy['budget'])
    if remaining<=0: return RetryDecision(None,'deadline')
    return retry_decision(attempt=attempt,elapsed=now-started,status=status,retry_after=retry_after,**policy)

def retry_timeout(policy,started,now,*,maximum=None):
    remaining=retry_remaining(started,now,policy['budget'])
    if maximum is not None:
        if type(maximum) not in (int,float) or not isfinite(maximum) or maximum<=0: raise ValueError('Invalid timeout')
        remaining=min(remaining,maximum)
    if remaining<=0 or remaining<policy['minimum_attempt_time']: raise TimeoutError('Retry deadline exhausted')
    return remaining

def retry_after_seconds(value,*,now=None):
    from email.utils import parsedate_to_datetime
    from datetime import datetime,timezone
    if value is None: return None
    if not isinstance(value,str) or len(value)>200: raise ValueError('Invalid Retry-After')
    if value.isascii() and value.isdigit(): return int(value)
    try: target=parsedate_to_datetime(value)
    except (ValueError,TypeError,OverflowError) as exc: raise ValueError('Invalid Retry-After') from exc
    if target.tzinfo is None: raise ValueError('Invalid Retry-After date')
    now=datetime.now(timezone.utc) if now is None else now
    if now.utcoffset() is None: raise ValueError('Aware clock required')
    return max(0,(target-now).total_seconds())

def retry_response_decision(response,policy,attempt,started,now):
    value=response.headers.get('Retry-After')
    return retry_admit(policy,attempt,started,now,response.status_code,retry_after=retry_after_seconds(value))

def run_retry(request,policy,*,clock=None,sleep=None):
    import time
    clock=time.monotonic if clock is None else clock; sleep=time.sleep if sleep is None else sleep
    start=clock()
    for attempt in range(1,policy['maximum_attempts']+1):
        response=request(retry_timeout(policy,start,clock()))
        decision=retry_response_decision(response,policy,attempt,start,clock())
        if decision.delay is None: return response
        sleep(decision.delay)
    raise RuntimeError('Unreachable retry state')

async def run_retry_async(request,policy,*,clock=None,sleep=None):
    import asyncio,time
    clock=time.monotonic if clock is None else clock; sleep=asyncio.sleep if sleep is None else sleep
    start=clock()
    for attempt in range(1,policy['maximum_attempts']+1):
        timeout=retry_timeout(policy,start,clock())
        response=await asyncio.wait_for(request(timeout),timeout=timeout)
        decision=retry_response_decision(response,policy,attempt,start,clock())
        if decision.delay is None: return response
        await sleep(decision.delay)
    raise RuntimeError('Unreachable retry state')

def retry_schedule(policy,status,*,attempt=1,elapsed=0):
    if type(attempt) is not int or attempt<1: raise ValueError('Invalid attempt')
    result=[]
    for i in range(attempt,policy['maximum_attempts']+1):
        decision=retry_decision(attempt=i,elapsed=elapsed,status=status,**policy)
        result.append(decision)
        if decision.delay is None: break
        elapsed+=decision.delay+policy['minimum_attempt_time']
    return tuple(result)

def retry_budget_report(policy,status,*,attempt=1,elapsed=0):
    plan=retry_schedule(policy,status,attempt=attempt,elapsed=elapsed)
    return {'retries':sum(d.delay is not None for d in plan),'sleep_seconds':sum(d.delay or 0 for d in plan),'stop_reason':plan[-1].reason if plan else 'attempt_limit'}
