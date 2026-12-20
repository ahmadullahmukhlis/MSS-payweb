import math

def _duration(value):
    if type(value) not in (int,float) or not 0<=value<=1e15:
        raise ValueError("Invalid duration")
    return value

def seconds_to_ms(value):
    return _duration(value)*1000

def ms_to_seconds(value):
    return _duration(value)/1000

def mean_duration(values):
    items=[_duration(v) for v in values]
    return math.fsum(items)/len(items) if items else 0.0

def duration_range(values):
    items=[_duration(v) for v in values]
    return max(items)-min(items) if items else 0.0

def slow_count(values,threshold):
    threshold=_duration(threshold)
    return sum(_duration(v)>threshold for v in values)
