from dataclasses import dataclass
import math
@dataclass(frozen=True)
class LatencySummary:
    count:int
    minimum:float|None
    maximum:float|None
    mean:float|None
    p95:float|None

def summarize_latency(samples,*,limit=100000):
    if type(limit) is not int or limit<1: raise ValueError("Invalid limit")
    values=[]
    for sample in samples:
        if len(values)>=limit: raise ValueError("Sample limit exceeded")
        if type(sample) not in (float,int) or not math.isfinite(sample) or sample<0: raise ValueError("Invalid sample")
        values.append(sample)
    if not values: return LatencySummary(0,None,None,None,None)
    values.sort()
    n=len(values)
    return LatencySummary(n,values[0],values[-1],math.fsum(v/n for v in values),values[math.ceil(n*.95)-1])


def latency_percentiles(samples,percentiles=(50,95,99),*,limit=100000):
    if type(limit) is not int or not 1<=limit<=1000000 or not isinstance(percentiles,(tuple,list)) or not 1<=len(percentiles)<=20 or any(type(p) is not int or not 1<=p<=100 for p in percentiles):raise ValueError("Invalid percentile policy")
    from itertools import islice
    values=list(islice(samples,limit+1))
    if len(values)>limit:raise ValueError("Sample limit exceeded")
    summarize_latency(values,limit=limit)
    values.sort()
    return {p:values[math.ceil(len(values)*p/100)-1] if values else None for p in percentiles}


def latency_values(samples,*,limit=100000):
    from itertools import islice
    if type(limit) is not int or not 1<=limit<=1000000: raise ValueError('Invalid limit')
    rows=tuple(islice(samples,limit+1));summarize_latency(rows,limit=limit)
    return rows


def latency_median(samples,**limits):
    from statistics import median
    rows=latency_values(samples,**limits)
    return median(rows) if rows else None


def latency_variance(samples,**limits):
    from statistics import pvariance
    rows=latency_values(samples,**limits)
    return pvariance(rows) if rows else None


def latency_budget(samples,threshold,**limits):
    if type(threshold) not in (int,float) or not math.isfinite(threshold) or threshold<0: raise ValueError('Invalid threshold')
    rows=latency_values(samples,**limits);passed=sum(v<=threshold for v in rows)
    return {'count':len(rows),'passed':passed,'breached':len(rows)-passed,'ratio':passed/len(rows) if rows else None}


def latency_histogram(samples,boundaries,**limits):
    if not isinstance(boundaries,(tuple,list)) or not 1<=len(boundaries)<=100 or any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in boundaries) or any(a>=b for a,b in zip(boundaries,boundaries[1:])): raise ValueError('Invalid histogram')
    from bisect import bisect_left
    counts=[0]*(len(boundaries)+1)
    for v in latency_values(samples,**limits): counts[bisect_left(boundaries,v)]+=1
    return tuple(counts)


def latency_slo(samples,*,threshold,target=.95,min_samples=1,**limits):
    if type(target) not in (int,float) or not 0<=target<=1 or type(min_samples) is not int or min_samples<1: raise ValueError('Invalid SLO')
    report=latency_budget(samples,threshold,**limits)
    return {**report,'met':report['count']>=min_samples and report['ratio']>=target}


def latency_trimmed_mean(samples,*,trim=.1,**limits):
    if type(trim) not in (int,float) or not 0<=trim<.5: raise ValueError('Invalid trim')
    rows=sorted(latency_values(samples,**limits));n=int(len(rows)*trim);rows=rows[n:len(rows)-n] if n else rows
    return math.fsum(v/len(rows) for v in rows) if rows else None


def latency_delta(previous,current,**limits):
    a,b=(summarize_latency(latency_values(v,**limits)) for v in (previous,current))
    return {k:getattr(b,k)-getattr(a,k) if getattr(a,k) is not None and getattr(b,k) is not None else None for k in ('mean','p95','maximum')}


def latency_group_reports(groups,*,threshold,limit=100000):
    if not isinstance(groups,dict) or len(groups)>100 or any(not isinstance(k,str) or not k for k in groups): raise ValueError('Invalid groups')
    return {k:latency_budget(v,threshold,limit=limit) for k,v in groups.items()}


def require_latency_slo(samples,**options):
    report=latency_slo(samples,**options)
    if not report['met']: raise RuntimeError('Latency SLO not met')
    return report
