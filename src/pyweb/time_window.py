from dataclasses import dataclass
from datetime import datetime, timezone
@dataclass(frozen=True)
class TimeWindow:
    start: datetime
    end: datetime
    def __post_init__(self):
        if any(v.utcoffset() is None for v in (self.start,self.end)): raise ValueError("Timezone required")
        object.__setattr__(self,'start',self.start.astimezone(timezone.utc))
        object.__setattr__(self,'end',self.end.astimezone(timezone.utc))
        if self.end<=self.start: raise ValueError("Invalid interval")
    def contains(self, instant):
        if instant.utcoffset() is None: raise ValueError("Timezone required")
        return self.start<=instant<self.end
    def overlaps(self, other): return self.start<other.end and other.start<self.end
    def intersection(self, other):
        return TimeWindow(max(self.start,other.start),min(self.end,other.end)) if self.overlaps(other) else None
    @property
    def seconds(self): return (self.end-self.start).total_seconds()

    def duration(self):
        return self.end - self.start

    def contains_window(self, other):
        return self.start <= other.start and other.end <= self.end

    def touches(self, other):
        return self.end == other.start or other.end == self.start

    def merge(self, other):
        if not (self.overlaps(other) or self.touches(other)):
            raise ValueError("Cannot merge disjoint windows")
        return TimeWindow(min(self.start, other.start), max(self.end, other.end))

    def gap(self, other):
        if self.overlaps(other) or self.touches(other):
            return None
        return TimeWindow(min(self.end, other.end), max(self.start, other.start))

    def subtract(self, other):
        intersection = self.intersection(other)
        if intersection is None:
            return (self,)
        result = []
        if self.start < intersection.start:
            result.append(TimeWindow(self.start, intersection.start))
        if intersection.end < self.end:
            result.append(TimeWindow(intersection.end, self.end))
        return tuple(result)

    def shift(self, delta):
        from datetime import timedelta
        if not isinstance(delta, timedelta):
            raise TypeError("Expected timedelta")
        return TimeWindow(self.start + delta, self.end + delta)

    def split_at(self, instant):
        if instant.utcoffset() is None:
            raise ValueError("Timezone required")
        if not self.start < instant < self.end:
            raise ValueError("Split must be strictly inside the window")
        return TimeWindow(self.start, instant), TimeWindow(instant, self.end)

    def split_every(self, delta, *, maximum=1000):
        from datetime import timedelta
        if not isinstance(delta, timedelta) or delta <= timedelta(0):
            raise ValueError("Expected positive timedelta")
        if type(maximum) is not int or not 1 <= maximum <= 100000:
            raise ValueError("Invalid split budget")
        count, remainder = divmod(self.duration(), delta)
        if count + bool(remainder) > maximum:
            raise ValueError("Split budget exceeded")
        result = []
        start = self.start
        while start < self.end:
            end = self.end if self.end - start <= delta else start + delta
            result.append(TimeWindow(start, end))
            start = end
        return tuple(result)

    def overlap_duration(self, other):
        from datetime import timedelta
        intersection = self.intersection(other)
        return intersection.duration() if intersection else timedelta(0)

    def midpoint(self):
        return self.start+self.duration()/2

    def before(self,instant):
        if instant.utcoffset() is None:raise ValueError('Timezone required')
        return self.end<=instant

    def after(self,instant):
        if instant.utcoffset() is None:raise ValueError('Timezone required')
        return self.start>instant

    def elapsed_at(self,instant):
        if instant.utcoffset() is None:raise ValueError('Timezone required')
        from datetime import timedelta
        return max(timedelta(0),min(self.duration(),instant-self.start))

    def remaining_at(self,instant):
        return self.duration()-self.elapsed_at(instant)

    def progress_at(self,instant):
        return self.elapsed_at(instant)/self.duration()

    def expand(self,before,after):
        from datetime import timedelta
        if any(not isinstance(v,timedelta) or v<timedelta(0) for v in (before,after)):raise ValueError('Invalid expansion')
        return TimeWindow(self.start-before,self.end+after)

    def shrink(self,before,after):
        from datetime import timedelta
        if any(not isinstance(v,timedelta) or v<timedelta(0) for v in (before,after)):raise ValueError('Invalid shrink')
        return TimeWindow(self.start+before,self.end-after)

    def split_equal(self,parts):
        if type(parts) is not int or not 1<=parts<=1000:raise ValueError('Invalid part count')
        points=[self.start+self.duration()*i/parts for i in range(parts)]+[self.end]
        return tuple(TimeWindow(a,b) for a,b in zip(points,points[1:]))

    def as_dict(self):
        return {'start':self.start.isoformat(),'end':self.end.isoformat(),'seconds':self.seconds}
