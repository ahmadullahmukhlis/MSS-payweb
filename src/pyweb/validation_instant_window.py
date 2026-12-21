"""Timezone-aware instant windows with explicit endpoint semantics."""
from datetime import datetime, timezone, timedelta
from .validation_temporal import valid_instant


def _utc(value):
    if not valid_instant(value):
        raise ValueError("Expected timezone-aware instant")
    instant = datetime.fromisoformat(value) if isinstance(value, str) else value
    return instant.astimezone(timezone.utc)


class InstantWindow:
    def __init__(self, start, end, *, include_end=False, max_seconds=None):
        if type(include_end) is not bool:
            raise TypeError("Expected boolean endpoint policy")
        self.start, self.end = _utc(start), _utc(end)
        if self.end < self.start:
            raise ValueError("Reversed window")
        self.include_end = include_end
        if max_seconds is not None:
            if type(max_seconds) is not int or max_seconds < 0:
                raise ValueError("Invalid duration budget")
            if self.end - self.start > timedelta(seconds=max_seconds):
                raise ValueError("Window exceeds duration budget")

    def contains(self, value):
        current = _utc(value)
        return self.start <= current and (current <= self.end if self.include_end else current < self.end)

    def remaining(self, value):
        return max(timedelta(0), self.end - max(self.start, _utc(value)))

    def duration(self):
        return self.end-self.start

    def elapsed(self,value):
        return min(self.duration(),max(timedelta(0),_utc(value)-self.start))

    def is_before(self,value):
        return _utc(value)<self.start

    def is_after(self,value):
        instant=_utc(value)
        return instant>self.end or instant==self.end and not self.include_end

    def overlaps(self,other):
        return self.intersection(other) is not None

    def intersection(self,other):
        if not isinstance(other,InstantWindow): raise TypeError('Expected window')
        start=max(self.start,other.start);end=min(self.end,other.end)
        if start>end: return None
        include=self.contains(end) and other.contains(end)
        if start==end and not include: return None
        return InstantWindow(start,end,include_end=include)

    def shift(self,delta):
        if not isinstance(delta,timedelta): raise TypeError('Expected timedelta')
        return InstantWindow(self.start+delta,self.end+delta,include_end=self.include_end)

    def clamp(self,value):
        return min(self.end,max(self.start,_utc(value)))

    def as_dict(self):
        return {'start':self.start.isoformat(),'end':self.end.isoformat(),'include_end':self.include_end}

    @classmethod
    def from_dict(cls,data):
        if not isinstance(data,dict) or set(data)!={'start','end','include_end'}: raise ValueError('Invalid window')
        return cls(data['start'],data['end'],include_end=data['include_end'])
