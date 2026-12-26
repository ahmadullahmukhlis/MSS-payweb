"""Bounded monotonic segment analysis for ordered values."""
from itertools import islice

def _items(values):
    rows=tuple(islice(values,100001))
    if len(rows)>100000: raise ValueError("Collection limit exceeded")
    return rows

def _direction(left,right):
    if left==right: return 0
    if left<right: return 1
    if left>right: return -1
    raise ValueError("Values are not totally ordered")

def directions(values):
    rows=_items(values)
    return tuple(_direction(a,b) for a,b in zip(rows,rows[1:]))

def is_increasing(values,*,strict=False):
    return all(d>0 if strict else d>=0 for d in directions(values))

def is_decreasing(values,*,strict=False):
    return all(d<0 if strict else d<=0 for d in directions(values))

def monotonic_segments(values):
    rows=_items(values)
    if not rows: return ()
    start=0; trend=0; result=[]
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        direction=_direction(a,b)
        if direction and trend and direction!=trend:
            result.append((start,i+1,trend))
            start=i
        if direction: trend=direction
    result.append((start,len(rows),trend))
    return tuple(result)

def segment_values(values):
    rows=_items(values)
    return tuple(rows[a:b] for a,b,_ in monotonic_segments(rows))

def turning_points(values):
    return tuple(b-1 for _,b,_ in monotonic_segments(values)[:-1])

def longest_segment(values):
    return max(monotonic_segments(values),key=lambda row:row[1]-row[0],default=None)

def plateau_ranges(values):
    rows=_items(values); result=[]; start=0
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        if _direction(a,b):
            if i+1-start>1: result.append((start,i+1))
            start=i+1
    if len(rows)-start>1: result.append((start,len(rows)))
    return tuple(result)

def trend_changes(values): return len(turning_points(values))

def segment_report(values):
    rows=_items(values)
    return {"count":len(rows),"segments":monotonic_segments(rows),"turns":turning_points(rows),"plateaus":plateau_ranges(rows)}
