from time import monotonic
from math import isfinite
from inspect import isawaitable,iscoroutine,iscoroutinefunction
from functools import wraps

def _valid_name(name):
    return isinstance(name,str) and 1<=len(name)<=200 and bool(name.strip()) and not any(ord(c)<32 or ord(c)==127 for c in name)

def _sync_result(value):
    if isawaitable(value):
        if iscoroutine(value):value.close()
        raise TypeError("Expected synchronous callback")
    return value

def instrument(handler,record,*,name,clock=monotonic):
    if not callable(handler) or not callable(record) or not callable(clock) or not _valid_name(name):raise ValueError("Invalid instrumentation")
    if any(iscoroutinefunction(fn) for fn in (handler,record,clock)):raise TypeError("Expected synchronous callbacks")
    def stamp():
        try:
            value=_sync_result(clock())
            if type(value) in (int,float) and isfinite(value):return value
        except Exception:pass
        return None
    @wraps(handler)
    def run(payload,*args,**kwargs):
        start=stamp()
        outcome="failed"
        try:
            result=_sync_result(handler(payload,*args,**kwargs))
            outcome="completed"
            return result
        finally:
            end=stamp()
            if start is not None and end is not None:
                try:
                    elapsed=end-start
                    if isfinite(elapsed):_sync_result(record({"handler":name,"outcome":outcome,"seconds":max(0,elapsed)}))
                except Exception:pass
    return run

def validate_samples(samples):
    import math
    if not isinstance(samples,(tuple,list)) or len(samples)>10000:raise ValueError("Invalid samples")
    for row in samples:
        if not isinstance(row,dict) or not _valid_name(row.get("handler")) or row.get("outcome") not in ("completed","failed") or type(row.get("seconds")) not in (int,float) or not math.isfinite(row["seconds"]) or row["seconds"]<0:raise ValueError("Invalid handler sample")
    return tuple({"handler":r["handler"],"outcome":r["outcome"],"seconds":r["seconds"]} for r in samples)

def handler_names(samples):
    return tuple(sorted({r["handler"] for r in validate_samples(samples)}))

def handler_samples(samples,name):
    return tuple(r for r in validate_samples(samples) if r["handler"]==name)

def outcome_counts(samples):
    from collections import Counter
    return dict(Counter(r["outcome"] for r in validate_samples(samples)))

def mean_latency(samples):
    from statistics import mean
    samples=validate_samples(samples)
    return mean(r["seconds"] for r in samples) if samples else None

def percentile_latency(samples,percentile):
    import math
    if type(percentile) not in (int,float) or not 0<percentile<=100:raise ValueError("Invalid percentile")
    values=sorted(r["seconds"] for r in validate_samples(samples))
    return values[math.ceil(len(values)*percentile/100)-1] if values else None

def failure_ratio(samples):
    counts=outcome_counts(samples)
    return counts.get("failed",0)/len(samples) if samples else None

def slow_handlers(samples,threshold):
    import math
    if type(threshold) not in (int,float) or not math.isfinite(threshold) or threshold<0:raise ValueError("Invalid latency threshold")
    return tuple(sorted({r["handler"] for r in validate_samples(samples) if r["seconds"]>=threshold}))

def latency_report(samples):
    return {"count":len(validate_samples(samples)),"mean":mean_latency(samples),"p95":percentile_latency(samples,95),"failure_ratio":failure_ratio(samples),"outcomes":outcome_counts(samples)}

def per_handler_report(samples):
    groups={}
    for row in validate_samples(samples):groups.setdefault(row["handler"],[]).append(row)
    return {name:latency_report(groups[name]) for name in sorted(groups)}

def latency_slo(*,p95,failure_rate,min_samples=1):
    if type(p95) not in (int,float) or not isfinite(p95) or p95<0 or type(failure_rate) not in (int,float) or not 0<=failure_rate<=1 or type(min_samples) is not int or min_samples<1:raise ValueError('Invalid SLO')
    return {'p95':p95,'failure_rate':failure_rate,'min_samples':min_samples}

def latency_slo_report(samples,policy):
    p=latency_slo(**policy);r=latency_report(samples)
    issues=[]
    if r['count']<p['min_samples']:issues.append('samples')
    if r['p95'] is not None and r['p95']>p['p95']:issues.append('latency')
    if r['failure_ratio'] is not None and r['failure_ratio']>p['failure_rate']:issues.append('failure_rate')
    return {**r,'ready':not issues,'issues':tuple(issues)}

def latency_slo_require(samples,policy):
    r=latency_slo_report(samples,policy)
    if not r['ready']:raise RuntimeError('Handler SLO failed')
    return r

def latency_slo_fleet(samples,policies):
    if not isinstance(policies,dict) or not 1<=len(policies)<=1000:raise ValueError('Invalid policies')
    validate_samples(samples)
    return {k:latency_slo_report(handler_samples(samples,k),v) for k,v in policies.items()}

def latency_slo_failures(samples,policies):
    return tuple(k for k,v in latency_slo_fleet(samples,policies).items() if not v['ready'])

def latency_slo_gate(samples,policies):
    r=latency_slo_fleet(samples,policies)
    if any(not v['ready'] for v in r.values()):raise RuntimeError('Fleet SLO failed')
    return r

def latency_histogram(samples,bounds):
    if not isinstance(bounds,(list,tuple)) or not 1<=len(bounds)<=100 or any(type(v) not in (int,float) or not isfinite(v) or v<0 for v in bounds) or any(a>=b for a,b in zip(bounds,bounds[1:])):raise ValueError('Invalid bounds')
    values=[v['seconds'] for v in validate_samples(samples)]
    return {'buckets':tuple((b,sum(v<=b for v in values)) for b in bounds),'overflow':sum(v>bounds[-1] for v in values)}

def latency_by_outcome(samples):
    rows=validate_samples(samples)
    return {k:latency_report([v for v in rows if v['outcome']==k]) for k in ('completed','failed')}

def latency_budget_remaining(samples,maximum):
    if type(maximum) not in (int,float) or not isfinite(maximum) or maximum<0:raise ValueError('Invalid budget')
    return maximum-sum(v['seconds'] for v in validate_samples(samples))

def latency_require_budget(samples,maximum):
    remaining=latency_budget_remaining(samples,maximum)
    if remaining<0:raise RuntimeError('Latency budget exceeded')
    return remaining

def async_metric_clock(clock):
    try:
        value=_sync_result(clock())
        return value if type(value) in (int,float) and isfinite(value) else None
    except Exception:return None

def async_metric_sample(name,outcome,start,end):
    if not _valid_name(name) or outcome not in ("completed","failed"):raise ValueError("Invalid sample identity")
    if any(type(v) not in (int,float) or not isfinite(v) for v in (start,end)) or not isfinite(end-start) or end<start:return None
    return {"handler":name,"outcome":outcome,"seconds":end-start}

def instrument_async(handler,record,*,name,clock=monotonic):
    import inspect
    if not callable(handler) or not callable(record) or not callable(clock) or not _valid_name(name):raise ValueError("Invalid instrumentation")
    if iscoroutinefunction(clock):raise TypeError("Expected synchronous clock")
    @wraps(handler)
    async def run(payload,*args,**kwargs):
        start=async_metric_clock(clock);outcome="failed"
        try:
            result=handler(payload,*args,**kwargs)
            if inspect.isawaitable(result):result=await result
            outcome="completed"
            return result
        finally:
            sample=async_metric_sample(name,outcome,start,async_metric_clock(clock))
            if sample is not None:
                try:
                    result=record(sample)
                    if inspect.isawaitable(result):await result
                except Exception:pass
    return run

def handler_latency_contract(max_p95,max_failure,minimum=1):
    if type(max_p95) not in (int,float) or not isfinite(max_p95) or max_p95<0 or type(max_failure) not in (int,float) or not isfinite(max_failure) or not 0<=max_failure<=1 or type(minimum) is not int or minimum<1:raise ValueError("Invalid latency policy")
    return {"max_p95":max_p95,"max_failure":max_failure,"minimum":minimum}

def handler_latency_evaluate(samples,policy):
    policy=handler_latency_contract(**policy);row=latency_report(samples)
    return {**row,"ready":row["count"]>=policy["minimum"] and row["p95"]<=policy["max_p95"] and row["failure_ratio"]<=policy["max_failure"]}

def handler_latency_require(samples,policy):
    row=handler_latency_evaluate(samples,policy)
    if not row["ready"]:raise RuntimeError("Latency budget exceeded")
    return row

def handler_latency_fleet(samples,policies):
    if not isinstance(policies,dict) or not 1<=len(policies)<=1000:raise ValueError("Invalid policies")
    return {k:handler_latency_evaluate(handler_samples(samples,k),v) for k,v in policies.items()}

def handler_latency_failed(samples,policies):
    return tuple(k for k,v in handler_latency_fleet(samples,policies).items() if not v["ready"])

def handler_latency_regression(previous,current):
    a,b=map(per_handler_report,(previous,current))
    return {k:{"p95_delta":b[k]["p95"]-a[k]["p95"],"failure_delta":b[k]["failure_ratio"]-a[k]["failure_ratio"]} for k in a.keys()&b.keys()}

def handler_latency_gate(load,policies):
    from .orm_tools import sync_call
    return lambda:not handler_latency_failed(sync_call(load),policies)


def latency_objective_budget(samples,*,threshold,objective=0.99):
    """Count completed jobs within a latency objective; failures are bad events."""
    from fractions import Fraction
    if type(threshold) not in (int,float) or not isfinite(threshold) or threshold<0:
        raise ValueError("Invalid latency threshold")
    if type(objective) not in (int,float) or not isfinite(objective) or not 0<objective<=1:
        raise ValueError("Invalid objective")
    rows=validate_samples(samples)
    total=len(rows)
    good=sum(row["outcome"]=="completed" and row["seconds"]<=threshold for row in rows)
    bad=total-good
    allowed=Fraction(total)*(1-Fraction(str(objective)))
    whole=allowed.numerator//allowed.denominator
    return {"total":total,"good":good,"bad":bad,"allowed_bad":whole,
            "remaining_bad":max(0,whole-bad),"exceeded":bad>whole,
            "attainment":good/total if total else None,
            "burn_rate":float(Fraction(bad)/allowed) if allowed else None}

def latency_threshold_report(samples,threshold):
    """Return completed/failed event counts, including the exact threshold boundary."""
    if type(threshold) not in (int,float) or not isfinite(threshold) or threshold<0:raise ValueError("Invalid latency threshold")
    rows=validate_samples(samples)
    on_time=sum(r["outcome"]=="completed" and r["seconds"]<=threshold for r in rows)
    failed=sum(r["outcome"]=="failed" for r in rows)
    late=len(rows)-on_time-failed
    return {"total":len(rows),"on_time":on_time,"late":late,"failed":failed}
