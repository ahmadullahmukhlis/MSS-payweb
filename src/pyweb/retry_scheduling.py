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
