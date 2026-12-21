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

