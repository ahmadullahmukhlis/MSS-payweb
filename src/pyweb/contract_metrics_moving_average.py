import math
from collections import deque

def _series(values,window):
    if not isinstance(values,(list,tuple)) or len(values)>10000 or type(window) is not int or not 1<=window<=10000:
        raise ValueError("Invalid series")
    if any(type(v) not in (int,float) or not -1e100<=v<=1e100 for v in values):
        raise ValueError("Invalid sample")
    return values

def rolling_sum(values,window):
    values=_series(values,window)
    return tuple(math.fsum(values[i-window:i]) for i in range(window,len(values)+1))

def rolling_mean(values,window):
    return tuple(v/window for v in rolling_sum(values,window))

def rolling_min(values,window):
    values=_series(values,window)
    return tuple(min(values[i-window:i]) for i in range(window,len(values)+1))

def rolling_max(values,window):
    values=_series(values,window)
    return tuple(max(values[i-window:i]) for i in range(window,len(values)+1))

def rolling_range(values,window):
    return tuple(b-a for a,b in zip(rolling_min(values,window),rolling_max(values,window)))
