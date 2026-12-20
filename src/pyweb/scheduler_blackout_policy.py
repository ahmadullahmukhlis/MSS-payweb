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
