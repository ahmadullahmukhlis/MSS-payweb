from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class RetrySchedule:
    delays: tuple[float,...]
    def __post_init__(self):
        delays=tuple(self.delays)
        if any(type(x) not in (int,float) or not isfinite(x) or x<0 for x in delays): raise ValueError('Invalid retry delays')
        object.__setattr__(self,'delays',delays)

def _attempt(value):
    if type(value) is not int or value<1: raise ValueError('Attempt must be positive integer')
    return value

def retry_count(schedule):
    return len(schedule.delays)


def retry_max_attempts(schedule):
    return retry_count(schedule)+1


def retry_delay(schedule,attempt):
    index=_attempt(attempt)-1
    return schedule.delays[index] if index<len(schedule.delays) else None


def retry_allowed(schedule,attempt):
    return retry_delay(schedule,attempt) is not None


def retry_remaining(schedule,attempt):
    return max(0,retry_count(schedule)-_attempt(attempt)+1)


def retry_wait_total(schedule):
    return sum(schedule.delays)


def retry_elapsed(schedule,attempt):
    return sum(schedule.delays[:_attempt(attempt)-1])


def retry_due_at(schedule,attempt,now):
    delay=retry_delay(schedule,attempt)
    return None if delay is None else now+delay


def retry_fixed(count,delay):
    if type(count) is not int or count<0 or count>10000: raise ValueError('Invalid count')
    return RetrySchedule((delay,)*count)


def retry_exponential(count,initial,factor=2,cap=3600):
    if type(count) is not int or not 0<=count<=10000 or not all(type(v) in (int,float) and isfinite(v) for v in (initial,factor,cap)) or initial<0 or factor<1 or cap<0: raise ValueError('Invalid backoff')
    values=[]; current=min(initial,cap)
    for _ in range(count):
        values.append(current); current=min(cap,current*factor)
    return RetrySchedule(tuple(values))

def retry_validate_budget(schedule,*,maximum=10000):
    if not isinstance(schedule,RetrySchedule) or type(maximum) is not int or not 0<=maximum<=10000 or len(schedule.delays)>maximum: raise ValueError("Invalid retry budget")
    return schedule

def retry_limit_wait(schedule,seconds):
    if type(seconds) not in (int,float) or not isfinite(seconds) or seconds<0: raise ValueError("Invalid wait")
    values=[];total=0
    for d in retry_validate_budget(schedule).delays:
        if total+d>seconds: break
        values.append(d);total+=d
    return RetrySchedule(tuple(values))

def retry_deadline_schedule(schedule,now,deadline):
    if any(type(v) not in (int,float) or not isfinite(v) for v in (now,deadline)) or deadline<now: raise ValueError("Invalid deadline")
    return retry_limit_wait(schedule,deadline-now)

def retry_timestamps(schedule,start):
    if type(start) not in (int,float) or not isfinite(start): raise ValueError("Invalid start")
    from itertools import accumulate
    rows=tuple(start+v for v in accumulate(retry_validate_budget(schedule).delays))
    if any(not isfinite(v) for v in rows): raise ValueError("Timestamp overflow")
    return rows

def retry_slice(schedule,*,start_attempt=1,maximum=10000):
    index=_attempt(start_attempt)-1
    if type(maximum) is not int or not 0<=maximum<=10000: raise ValueError("Invalid limit")
    return RetrySchedule(retry_validate_budget(schedule).delays[index:index+maximum])

def retry_cap(schedule,maximum_delay):
    if type(maximum_delay) not in (int,float) or not isfinite(maximum_delay) or maximum_delay<0: raise ValueError("Invalid maximum")
    return RetrySchedule(tuple(min(v,maximum_delay) for v in retry_validate_budget(schedule).delays))

def retry_linear(count,initial,step,*,cap=3600):
    if type(count) is not int or not 0<=count<=10000 or any(type(v) not in (int,float) or not isfinite(v) or v<0 for v in (initial,step,cap)): raise ValueError("Invalid schedule")
    return RetrySchedule(tuple(min(cap,initial+i*step) for i in range(count)))

def retry_deterministic_jitter(schedule,key,*,fraction=.25):
    import hashlib
    if not isinstance(key,str) or not 1<=len(key)<=200 or type(fraction) not in (int,float) or not 0<=fraction<=1: raise ValueError("Invalid jitter")
    return RetrySchedule(tuple(d*(1-fraction+fraction*int.from_bytes(hashlib.sha256(f"{key}:{i}".encode()).digest()[:8],"big")/2**64) for i,d in enumerate(retry_validate_budget(schedule).delays)))

def retry_schedule_report(schedule,*,start=0):
    stamps=retry_timestamps(schedule,start)
    return {"attempts":retry_max_attempts(schedule),"total_delay":retry_wait_total(schedule),"next":stamps[0] if stamps else None,"last":stamps[-1] if stamps else None}

def retry_require_deadline(schedule,now,deadline):
    if retry_deadline_schedule(schedule,now,deadline)!=schedule: raise ValueError("Schedule exceeds deadline")
    return retry_timestamps(schedule,now)
