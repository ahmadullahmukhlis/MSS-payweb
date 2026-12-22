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
