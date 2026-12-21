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


def window_seconds(window):
    if not isinstance(window,InstantWindow): raise TypeError('Expected window')
    return window.duration().total_seconds()


def window_contains_all(window,values,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    rows=tuple(islice(values,maximum+1))
    if len(rows)>maximum: raise ValueError('Value budget exceeded')
    return all(window.contains(v) for v in rows)


def window_select(window,values,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    rows=tuple(islice(values,maximum+1))
    if len(rows)>maximum: raise ValueError('Value budget exceeded')
    return tuple(v for v in rows if window.contains(v))


def window_partition(window,seconds,*,maximum=1000):
    if type(seconds) is not int or seconds<1 or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid partition')
    step=timedelta(seconds=seconds);start=window.start;rows=[]
    while start<window.end:
        if len(rows)>=maximum: raise ValueError('Partition budget exceeded')
        end=min(window.end,start+step);rows.append(InstantWindow(start,end,include_end=window.include_end and end==window.end));start=end
    if not rows and window.include_end: rows.append(InstantWindow(window.start,window.end,include_end=True))
    return tuple(rows)


def window_state(window,value):
    return 'before' if window.is_before(value) else 'after' if window.is_after(value) else 'inside'


def window_require(window,value):
    if not window.contains(value): raise ValueError('Instant outside window')
    return _utc(value)


def window_progress(window,value):
    duration=window.duration()
    return window.elapsed(value)/duration if duration else None


def window_intersection_many(windows):
    from itertools import islice
    rows=tuple(islice(windows,101))
    if not 1<=len(rows)<=100 or any(not isinstance(v,InstantWindow) for v in rows): raise ValueError('Invalid windows')
    result=rows[0]
    for window in rows[1:]:
        result=result.intersection(window)
        if result is None: break
    return result


def window_gap(left,right):
    if not isinstance(left,InstantWindow) or not isinstance(right,InstantWindow): raise TypeError('Expected windows')
    return max(timedelta(0),right.start-left.end,left.start-right.end)


def window_rule(window):
    if not isinstance(window,InstantWindow): raise TypeError('Expected window')
    def rule(value):
        try: return window.contains(value)
        except (ValueError,TypeError): return False
    return rule

def window_empty(window):
    return window.start==window.end and not window.include_end

def window_midpoint(window):
    return window.start+window.duration()/2

def window_contains_window(outer,inner):
    if not isinstance(outer,InstantWindow) or not isinstance(inner,InstantWindow): raise TypeError('Expected windows')
    return window_empty(inner) or (outer.contains(inner.start) and inner.end<=outer.end and (not inner.include_end or outer.contains(inner.end)))

def window_union(left,right):
    if not isinstance(left,InstantWindow) or not isinstance(right,InstantWindow): raise TypeError('Expected windows')
    if window_empty(left): return (right,)
    if window_empty(right): return (left,)
    a,b=sorted((left,right),key=lambda x:x.start)
    if a.end<b.start: return a,b
    end=max(a.end,b.end)
    return (InstantWindow(a.start,end,include_end=a.contains(end) or b.contains(end)),)

def window_merge_many(windows,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid window budget')
    rows=tuple(islice(windows,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,InstantWindow) for v in rows): raise ValueError('Invalid windows')
    result=[]
    for row in sorted((v for v in rows if not window_empty(v)),key=lambda x:x.start):
        if result: result[-1:]=window_union(result[-1],row)
        else: result.append(row)
    return tuple(result)

def window_total_duration(windows):
    return sum((w.duration() for w in window_merge_many(windows)),timedelta(0))

def window_coverage(window,windows):
    from fractions import Fraction
    if not window.duration(): return None
    rows=[v for row in window_merge_many(windows) if (v:=window.intersection(row)) is not None]
    unit=timedelta(microseconds=1)
    return Fraction(window_total_duration(rows)//unit,window.duration()//unit)

def window_split_at(window,value):
    point=_utc(value)
    if not window.start<point<window.end: raise ValueError('Split outside window')
    return InstantWindow(window.start,point),InstantWindow(point,window.end,include_end=window.include_end)

def window_document(windows):
    return tuple(w.as_dict() for w in window_merge_many(windows))

def window_batch_states(window,values,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    rows=tuple(islice(values,maximum+1))
    if len(rows)>maximum: raise ValueError('Value budget exceeded')
    return tuple(window_state(window,v) for v in rows)
