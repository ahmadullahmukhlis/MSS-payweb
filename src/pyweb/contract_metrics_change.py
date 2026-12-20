import math
def _pair(a,b):
    if any(type(x) not in (int,float) or not -1e100<=x<=1e100 for x in (a,b)):
        raise ValueError("Invalid metric")
    return a,b
def metric_delta(before,after):
    a,b=_pair(before,after)
    return b-a
def absolute_change(before,after):
    return abs(metric_delta(before,after))
def relative_change(before,after):
    delta=metric_delta(before,after)
    return delta/abs(before) if before else None
def change_direction(before,after):
    delta=metric_delta(before,after)
    return "up" if delta>0 else "down" if delta<0 else "flat"
def threshold_crossed(before,after,threshold):
    _pair(before,threshold)
    _pair(after,threshold)
    return (before<threshold<=after) or (after<threshold<=before)
