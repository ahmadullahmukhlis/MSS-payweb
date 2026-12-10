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
