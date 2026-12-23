from bisect import bisect_left
from threading import Lock
import math
class LatencyHistogram:
    def __init__(self,buckets=(0.01,0.05,0.1,0.5,1,5)):
        values=tuple(buckets)
        if not values or len(values)>100 or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in values) or tuple(sorted(set(values)))!=values:raise ValueError("Invalid buckets")
        self.buckets=values
        self.counts=[0]*(len(values)+1)
        self.total=0.0
        self.lock=Lock()
    def observe(self,seconds):
        if type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds<0:raise ValueError("Invalid latency")
        with self.lock:
            self.counts[bisect_left(self.buckets,seconds)]+=1
            self.total+=seconds
    def snapshot(self):
        with self.lock:
            cumulative=[]
            running=0
            for count in self.counts:
                running+=count
                cumulative.append(running)
            return {"bounds":list(self.buckets),"cumulative_counts":cumulative,"count":running,"sum_seconds":self.total}

def histogram_count(histogram):
    return histogram.snapshot()["count"]

def histogram_mean(histogram):
    s=histogram.snapshot()
    return s["sum_seconds"]/s["count"] if s["count"] else None

def histogram_bucket_counts(histogram):
    s=histogram.snapshot()
    return tuple(b-a for a,b in zip([0]+s["cumulative_counts"],s["cumulative_counts"]))

def histogram_percentile_bound(histogram, percentile):
    if type(percentile) not in (int,float) or not 0<percentile<=100:
        raise ValueError("invalid percentile")
    s=histogram.snapshot()
    if not s["count"]: return None
    rank=math.ceil(percentile*s["count"]/100)
    return next((b for b,c in zip(s["bounds"],s["cumulative_counts"]) if c>=rank),None)

def histogram_overflow(histogram):
    return histogram_bucket_counts(histogram)[-1]

def histogram_reset(histogram):
    with histogram.lock:
        histogram.counts=[0]*len(histogram.counts)
        histogram.total=0.0
    return histogram

def histogram_observe_many(histogram, values, *, maximum=10000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100000: raise ValueError("invalid budget")
    rows=list(islice(values,maximum+1))
    if len(rows)>maximum or any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in rows): raise ValueError("invalid samples")
    with histogram.lock:
        total=histogram.total+math.fsum(rows)
        if not math.isfinite(total): raise ValueError("sum overflow")
        for v in rows: histogram.counts[bisect_left(histogram.buckets,v)]+=1
        histogram.total=total
    return histogram

def histogram_merge(left,right):
    s=right.snapshot()
    if tuple(s["bounds"])!=left.buckets: raise ValueError("different buckets")
    counts=[b-a for a,b in zip([0]+s["cumulative_counts"],s["cumulative_counts"])]
    with left.lock:
        total=left.total+s["sum_seconds"]
        if not math.isfinite(total): raise ValueError("sum overflow")
        left.counts=[a+b for a,b in zip(left.counts,counts)]
        left.total=total
    return left

def histogram_fraction_within(histogram,bound):
    s=histogram.snapshot()
    if bound not in s["bounds"]: raise ValueError("threshold must match bucket")
    return s["cumulative_counts"][s["bounds"].index(bound)]/s["count"] if s["count"] else None

def histogram_slo(histogram,bound,*,target=0.95):
    if type(target) not in (int,float) or not 0<=target<=1: raise ValueError("invalid target")
    fraction=histogram_fraction_within(histogram,bound)
    return {"threshold":bound,"fraction":fraction,"target":target,"met":fraction is not None and fraction>=target}
