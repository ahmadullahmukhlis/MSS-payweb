import math,random
def _validate(attempt,base,cap):
    if type(attempt) is not int or not 1<=attempt<=10000 or not math.isfinite(base) or not math.isfinite(cap) or not 0<=base<=cap:raise ValueError("Invalid retry parameters")
def fixed_delay(attempt,base,cap):
    _validate(attempt,base,cap);return base
def linear_delay(attempt,base,cap):
    _validate(attempt,base,cap);return min(cap,base*attempt)
def exponential_delay(attempt,base,cap):
    _validate(attempt,base,cap)
    if base==0:return 0
    try:return min(cap,math.ldexp(base,attempt-1))
    except OverflowError:return cap
def fibonacci_delay(attempt,base,cap):
    _validate(attempt,base,cap)
    if base==0:return 0
    a,b=1,1
    for _ in range(attempt-1):
        a,b=b,a+b
        if a*base>=cap:return cap
    return min(cap,a*base)
def full_jitter(delay,rng=None):
    _validate(1,delay,delay);return (rng or random).uniform(0,delay)
def equal_jitter(delay,rng=None):
    _validate(1,delay,delay);return delay/2+full_jitter(delay/2,rng)
def retry_delays(strategy,attempts,base,cap):
    _validate(attempts,base,cap);return [strategy(i,base,cap) for i in range(1,attempts+1)]
def total_delay(delays):
    values=list(delays)
    if any(not math.isfinite(v) or v<0 for v in values):raise ValueError("Invalid delay")
    return sum(values)
def within_budget(delays,budget):return total_delay(delays)<=budget
def remaining_budget(elapsed,budget):return max(0,budget-elapsed)
def retryable_status(status):return status in (408,429,500,502,503,504)
def retry_after_seconds(value):
    if not isinstance(value,str) or not value.isascii() or not value.isdigit():return None
    return int(value)

def retry_after_delay(value,now):
    from email.utils import parsedate_to_datetime
    from datetime import datetime
    if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError("Aware clock required")
    if not isinstance(value,str) or len(value)>128:return None
    seconds=retry_after_seconds(value)
    if seconds is not None:return seconds
    try:
        stamp=parsedate_to_datetime(value)
        if stamp.utcoffset() is None:return None
        return max(0,(stamp-now).total_seconds())
    except (ValueError,TypeError,OverflowError,AttributeError):return None

def bounded_retry_after(value,now,cap):
    _validate(1,0,cap)
    delay=retry_after_delay(value,now)
    return None if delay is None else min(delay,cap)

def retry_offsets(delays):
    from itertools import accumulate
    values=list(delays)
    total_delay(values)
    return tuple(accumulate(values))

def fit_retry_budget(delays,budget):
    _validate(1,0,budget)
    result=[];elapsed=0
    for delay in delays:
        _validate(1,delay,delay)
        if elapsed+delay>budget:break
        result.append(delay);elapsed+=delay
    return tuple(result)

def attempts_within_budget(delays,budget):
    return 1+len(fit_retry_budget(delays,budget))

def retry_deadlines(start,delays):
    from datetime import timedelta
    if start.utcoffset() is None:raise ValueError("Aware clock required")
    return tuple(start+timedelta(seconds=offset) for offset in retry_offsets(delays))

def retry_schedule(strategy,attempts,base,cap,budget):
    return fit_retry_budget(retry_delays(strategy,attempts,base,cap),budget)

def jittered_schedule(delays,rng=None):
    return tuple(full_jitter(delay,rng) for delay in delays)

def next_retry_delay(strategy,attempt,base,cap,elapsed,budget):
    _validate(1,0,budget)
    _validate(1,0,elapsed)
    delay=strategy(attempt,base,cap)
    _validate(1,delay,delay)
    return delay if elapsed+delay<=budget else None

def retry_plan_summary(delays):
    values=tuple(delays)
    total=total_delay(values)
    return {"retries":len(values),"attempts":len(values)+1,"total_delay":total,"maximum_delay":max(values,default=0)}
