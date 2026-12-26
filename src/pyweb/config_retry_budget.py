"""Exact retry budget calculations for bounded delay schedules."""
from itertools import islice
from .config_duration_values import parse_duration
from fractions import Fraction

def retry_delays(values):
    if isinstance(values,(str,bytes)): raise ValueError("Expected delay sequence")
    rows=tuple(islice(values,1001))
    if len(rows)>1000: raise ValueError("Attempt count exceeded")
    return tuple(map(parse_duration,rows))
def retry_wait_total(values): return sum(retry_delays(values))
def retry_attempt_count(values): return len(retry_delays(values))+1
def retry_offsets(values):
    from itertools import accumulate
    return (0,*accumulate(retry_delays(values)))
def retry_completion(values,attempt_duration):
    rows=retry_delays(values)
    return sum(rows)+(len(rows)+1)*parse_duration(attempt_duration)
def retry_fits(values,attempt_duration,budget):
    return retry_completion(values,attempt_duration)<=parse_duration(budget)
def retry_remaining(values,attempt_duration,budget):
    return max(0,parse_duration(budget)-retry_completion(values,attempt_duration))
def retry_admitted_prefix(values,attempt_duration,budget):
    rows=retry_delays(values)
    duration,remaining=map(parse_duration,(attempt_duration,budget))
    if duration>remaining: return 0
    remaining-=duration
    count=1
    for delay in rows:
        if delay+duration>remaining: break
        remaining-=delay+duration
        count+=1
    return count
def retry_utilization(values,attempt_duration,budget):
    maximum=parse_duration(budget)
    if not maximum: raise ValueError("Positive budget required")
    return Fraction(retry_completion(values,attempt_duration),maximum)
def retry_budget_report(values,attempt_duration,budget):
    rows=retry_delays(values)
    used=retry_completion(rows,attempt_duration); cap=parse_duration(budget)
    return {"attempts":len(rows)+1,"completion":used,"fits":used<=cap,
            "remaining":max(0,cap-used),"admitted":retry_admitted_prefix(rows,attempt_duration,cap)}
