import math

def _samples(samples):
    if not isinstance(samples,(tuple,list)) or len(samples)>10000:
        raise ValueError("Invalid samples")
    for t,v in samples:
        if type(t) is not int or type(v) not in (int,float) or not math.isfinite(v):
            raise ValueError("Invalid sample")
    return samples

def select_window(samples,start,end):
    if type(start) is not int or type(end) is not int or start>end:
        raise ValueError("Invalid window")
    return tuple((t,v) for t,v in _samples(samples) if start<=t<end)

def window_sum(samples,start,end):
    return math.fsum(v for _,v in select_window(samples,start,end))

def window_count(samples,start,end):
    return len(select_window(samples,start,end))

def window_mean(samples,start,end):
    values=select_window(samples,start,end)
    return math.fsum(v for _,v in values)/len(values) if values else None

def window_peak(samples,start,end):
    return max((v for _,v in select_window(samples,start,end)),default=None)
