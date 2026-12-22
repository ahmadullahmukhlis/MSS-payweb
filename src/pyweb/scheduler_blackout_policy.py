"""Compose calendar exclusions with bounded absolute blackout intervals."""
from datetime import datetime, timezone
from itertools import islice
from .scheduler_calendar_exclusions import CalendarGuard

def utc(value):
    if not isinstance(value,datetime) or value.utcoffset() is None:
        raise ValueError("Expected aware datetime")
    return value.astimezone(timezone.utc)

class BlackoutGuard:
    def __init__(self,guard,intervals,*,maximum=128):
        if not isinstance(guard,CalendarGuard) or type(maximum) is not int or not 1<=maximum<=1000:
            raise ValueError("Invalid guard policy")
        rows=list(islice(intervals,maximum+1))
        if len(rows)>maximum:
            raise ValueError("Too many blackout intervals")
        normalized=[]
        for start,end in rows:
            start,end=utc(start),utc(end)
            if start>=end:
                raise ValueError("Invalid blackout interval")
            normalized.append((start,end))
        merged=[]
        for start,end in sorted(normalized):
            if merged and start<=merged[-1][1]:
                merged[-1]=(merged[-1][0],max(end,merged[-1][1]))
            else:
                merged.append((start,end))
        self.guard,self.intervals=guard,tuple(merged)

    def permits(self,now):
        now=utc(now)
        return self.guard.permits(now) and not any(a<=now<b for a,b in self.intervals)

    def __call__(self):
        if self.permits(self.guard.clock()):
            return self.guard.callback()
        return None


def normalize_blackouts(intervals,*,maximum=128):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid maximum')
    rows=list(islice(intervals,maximum+1))
    if len(rows)>maximum: raise ValueError('Too many intervals')
    merged=[]
    for a,b in sorted((utc(a),utc(b)) for a,b in rows):
        if a>=b: raise ValueError('Invalid interval')
        if merged and a<=merged[-1][1]: merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else: merged.append((a,b))
    return tuple(merged)


def blackout_at(instant,intervals):
    instant=utc(instant)
    return next(((a,b) for a,b in normalize_blackouts(intervals) if a<=instant<b),None)


def blackout_duration(intervals):
    from datetime import timedelta
    return sum((b-a for a,b in normalize_blackouts(intervals)),timedelta())


def next_blackout(instant,intervals):
    instant=utc(instant)
    return next(((a,b) for a,b in normalize_blackouts(intervals) if a>=instant),None)


def blackout_release(instant,intervals):
    instant=utc(instant);active=blackout_at(instant,intervals)
    return active[1] if active else instant


def clip_blackouts(intervals,start,end):
    start,end=utc(start),utc(end)
    if start>=end: raise ValueError('Invalid interval')
    return tuple((max(a,start),min(b,end)) for a,b in normalize_blackouts(intervals) if a<end and b>start)


def available_intervals(start,end,intervals):
    start,end=utc(start),utc(end)
    result=[];cursor=start
    for a,b in clip_blackouts(intervals,start,end):
        if cursor<a: result.append((cursor,a))
        cursor=b
    if cursor<end: result.append((cursor,end))
    return tuple(result)


def available_duration(start,end,intervals):
    from datetime import timedelta
    return sum((b-a for a,b in available_intervals(start,end,intervals)),timedelta())


def blackout_report(start,end,intervals):
    rows=clip_blackouts(intervals,start,end)
    return {'blocked':blackout_duration(rows),'available':available_duration(start,end,rows),'intervals':rows}


def filter_blackout_instants(instants,intervals,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid maximum')
    rows=tuple(islice(instants,maximum+1));blocked=normalize_blackouts(intervals)
    if len(rows)>maximum: raise ValueError('Too many instants')
    return tuple(t for t in rows if not any(a<=utc(t)<b for a,b in blocked))

def blackout_contains(instant,intervals):
    return blackout_at(instant,intervals) is not None

def blackout_remaining(instant,intervals):
    from datetime import timedelta
    instant=utc(instant);row=blackout_at(instant,intervals)
    return row[1]-instant if row else timedelta(0)

def blackout_count(intervals):
    return len(normalize_blackouts(intervals))

def blackout_previous(instant,intervals):
    instant=utc(instant)
    return next(((a,b) for a,b in reversed(normalize_blackouts(intervals)) if b<=instant),None)

def blackout_intersects(start,end,intervals):
    return bool(clip_blackouts(intervals,start,end))

def blackout_fraction(start,end,intervals):
    start,end=utc(start),utc(end)
    return blackout_report(start,end,intervals)['blocked']/(end-start)

def available_slots(start,end,intervals,*,duration):
    from datetime import timedelta
    if not isinstance(duration,timedelta) or duration<=timedelta(0): raise ValueError('Invalid duration')
    return tuple((a,b) for a,b in available_intervals(start,end,intervals) if b-a>=duration)

def first_available_slot(start,end,intervals,*,duration):
    return next(((a,a+duration) for a,b in available_slots(start,end,intervals,duration=duration)),None)

def require_available_slot(start,end,intervals,*,duration):
    row=first_available_slot(start,end,intervals,duration=duration)
    if row is None: raise RuntimeError('No available slot')
    return row

def blackout_split_instants(instants,intervals,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid maximum')
    values=tuple(islice(instants,maximum+1));blocked=normalize_blackouts(intervals)
    if len(values)>maximum: raise ValueError('Too many instants')
    result={'available':[],'blocked':[]}
    for value in values:
        instant=utc(value);result['blocked' if any(a<=instant<b for a,b in blocked) else 'available'].append(value)
    return {k:tuple(v) for k,v in result.items()}

def blackout_union(left,right):
    from itertools import chain
    return normalize_blackouts(chain(left,right))

def blackout_intersection(left,right):
    a,b=map(normalize_blackouts,(left,right));result=[]
    for start,end in a:
        for lo,hi in b:
            if max(start,lo)<min(end,hi): result.append((max(start,lo),min(end,hi)))
    return tuple(result)

def blackout_difference(left,right):
    a,b=map(normalize_blackouts,(left,right))
    return tuple(span for start,end in a for span in available_intervals(start,end,b))

def blackout_window_budget(start,end,intervals,*,maximum_fraction):
    from math import isfinite
    if type(maximum_fraction) not in (float,int) or not isfinite(maximum_fraction) or not 0<=maximum_fraction<=1: raise ValueError('Invalid fraction')
    return blackout_fraction(start,end,intervals)<=maximum_fraction

def require_blackout_budget(start,end,intervals,*,maximum_fraction):
    rows=normalize_blackouts(intervals)
    if not blackout_window_budget(start,end,rows,maximum_fraction=maximum_fraction): raise ValueError('Blackout budget exceeded')
    return blackout_report(start,end,rows)

def last_available_slot(start,end,intervals,*,duration):
    rows=available_slots(start,end,intervals,duration=duration)
    return (rows[-1][1]-duration,rows[-1][1]) if rows else None

def available_slot_count(start,end,intervals,*,duration):
    return len(available_slots(start,end,intervals,duration=duration))

def blackout_transition_plan(start,end,intervals):
    return tuple({'instant':v,'blocked':blocked} for a,b in clip_blackouts(intervals,start,end) for v,blocked in ((a,True),(b,False)))

def blackout_require_clear(start,end,intervals):
    if blackout_intersects(start,end,intervals): raise ValueError('Blackout overlap')
    return utc(start),utc(end)

def blackout_batch_report(windows,intervals,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid budget')
    windows=tuple(islice(windows,maximum+1));rows=normalize_blackouts(intervals)
    if len(windows)>maximum: raise ValueError('Too many windows')
    return tuple(blackout_report(a,b,rows) for a,b in windows)
