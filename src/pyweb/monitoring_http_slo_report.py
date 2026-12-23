"""Aggregate bounded ResponseMetrics records into availability indicators."""
from itertools import islice
from math import isfinite

def availability_report(records,*,target=.999,maximum=10000):
    if type(target) not in (int,float) or not isfinite(target) or not 0<=target<=1 or type(maximum) is not int or not 1<=maximum<=100000:
        raise ValueError("Invalid availability policy")
    rows=list(islice(records,maximum+1))
    if len(rows)>maximum: raise ValueError("Record budget exceeded")
    ok=errors=incomplete=0
    for row in rows:
        if not isinstance(row,dict) or type(row.get("completed")) is not bool: raise ValueError("Invalid response record")
        status=row.get("status")
        if status is not None and (type(status) is not int or not 100<=status<=599): raise ValueError("Invalid status")
        if not row["completed"] or status is None: incomplete+=1
        elif status>=500: errors+=1
        else: ok+=1
    count=len(rows)
    ratio=ok/count if count else None
    return {"count":count,"successful":ok,"server_errors":errors,"incomplete":incomplete,"availability":ratio,"ready":ratio is not None and ratio>=target}

def availability_error_budget(records, *, target=0.999):
    report = availability_report(records, target=target)
    return max(0, int(report["count"] * (1-target) + 1e-9) - report["server_errors"] - report["incomplete"])

def availability_error_rate(records):
    report = availability_report(records)
    return None if not report["count"] else (report["server_errors"] + report["incomplete"]) / report["count"]

def availability_grouped(records, key, *, target=0.999, maximum=10000):
    from itertools import islice
    if type(maximum) is not int or maximum < 1:
        raise ValueError("invalid maximum")
    rows = list(islice(records, maximum + 1))
    if len(rows) > maximum:
        raise ValueError("too many records")
    groups = {}
    for row in rows:
        groups.setdefault(str(row.get(key, "unknown")), []).append(row)
    return {name: availability_report(group, target=target) for name, group in groups.items()}

def availability_by_method(records, **options):
    return availability_grouped(records, "method", **options)

def availability_by_route(records, **options):
    return availability_grouped(records, "route", **options)

def availability_compare(before, after):
    left, right = availability_report(before), availability_report(after)
    a, b = left["availability"], right["availability"]
    return {"before": a, "after": b, "delta": None if a is None or b is None else b-a}

def availability_minimum_sample(records, *, minimum=100, target=0.999):
    if type(minimum) is not int or minimum < 1:
        raise ValueError("invalid minimum")
    report = availability_report(records, target=target)
    return {**report, "sufficient_sample": report["count"] >= minimum}

def availability_require(records, *, target=0.999, minimum=1):
    report = availability_minimum_sample(records, minimum=minimum, target=target)
    if not report["sufficient_sample"] or report["availability"] is None or report["availability"] < target:
        raise ValueError("availability objective not met")
    return report

def availability_burn_rate(records, *, target=0.999):
    if not 0 <= target < 1:
        raise ValueError("target must be below one")
    rate = availability_error_rate(records)
    return None if rate is None else rate / (1-target)

def availability_recent(records, size, *, target=0.999):
    from collections import deque
    if type(size) is not int or not 1 <= size <= 10000:
        raise ValueError("invalid window size")
    return availability_report(deque(records, maxlen=size), target=target)
