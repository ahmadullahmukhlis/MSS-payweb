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
