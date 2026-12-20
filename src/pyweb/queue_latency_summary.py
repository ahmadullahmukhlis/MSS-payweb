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
