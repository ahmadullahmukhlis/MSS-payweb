from time import monotonic
from math import isfinite

def instrument(handler,record,*,name,clock=monotonic):
    if not callable(handler) or not callable(record) or not callable(clock) or not isinstance(name,str) or not 1<=len(name)<=200 or not name.strip():raise ValueError("Invalid instrumentation")
    def stamp():
        try:
            value=clock()
            if type(value) in (int,float) and isfinite(value):return value
        except Exception:pass
        return None
    def run(payload,*args,**kwargs):
        start=stamp()
        outcome="failed"
        try:
            result=handler(payload,*args,**kwargs)
            outcome="completed"
            return result
        finally:
            end=stamp()
            if start is not None and end is not None:
                try:
                    elapsed=end-start
                    if isfinite(elapsed):record({"handler":name,"outcome":outcome,"seconds":max(0,elapsed)})
                except Exception:pass
    return run

def validate_samples(samples):
    import math
    if not isinstance(samples,(tuple,list)) or len(samples)>10000:raise ValueError("Invalid samples")
    for row in samples:
        if not isinstance(row,dict) or not isinstance(row.get("handler"),str) or not row["handler"] or row.get("outcome") not in ("completed","failed") or type(row.get("seconds")) not in (int,float) or not math.isfinite(row["seconds"]) or row["seconds"]<0:raise ValueError("Invalid handler sample")
    return samples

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
    return {name:latency_report(handler_samples(samples,name)) for name in handler_names(samples)}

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
