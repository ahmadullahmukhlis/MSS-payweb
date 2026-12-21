from dataclasses import dataclass
from datetime import time
@dataclass(frozen=True)
class WeekdayWindow:
    weekdays: frozenset
    start: time
    end: time
    overnight: bool=False
    def __post_init__(self):
        days=frozenset(self.weekdays)
        if not days or any(type(d) is not int or not 0<=d<=6 for d in days): raise ValueError("Invalid weekdays")
        if type(self.overnight) is not bool or self.start.tzinfo is not None or self.end.tzinfo is not None or self.start==self.end:
            raise ValueError("Invalid local window")
        if self.overnight != (self.start>self.end):raise ValueError("Window order does not match overnight policy")
        object.__setattr__(self,"weekdays",days)
    def contains(self,instant):
        if instant.utcoffset() is None: raise ValueError("Timezone required")
        day=instant.weekday()
        clock=instant.time()
        if self.overnight:
            return (day in self.weekdays and clock>=self.start) or ((day-1)%7 in self.weekdays and clock<self.end)
        return day in self.weekdays and self.start<=clock<self.end


def weekday_window(weekdays,start,end):
    if not isinstance(start,time) or not isinstance(end,time): raise TypeError('Expected clock times')
    return WeekdayWindow(frozenset(weekdays),start,end,start>end)


def window_weekdays(window):
    if not isinstance(window,WeekdayWindow): raise TypeError('Expected window')
    return tuple(sorted(window.weekdays))


def window_seconds(window):
    from datetime import datetime,date,timedelta
    if not isinstance(window,WeekdayWindow): raise TypeError('Expected window')
    a=datetime.combine(date(2000,1,1),window.start);b=datetime.combine(date(2000,1,1),window.end)
    return ((b-a)+(timedelta(days=1) if window.overnight else timedelta())).total_seconds()


def window_weekly_seconds(window):
    return window_seconds(window)*len(window_weekdays(window))


def window_in_zone(window,instant,zone):
    from zoneinfo import ZoneInfo
    if not isinstance(window,WeekdayWindow) or instant.utcoffset() is None: raise ValueError('Expected window and aware instant')
    return window.contains(instant.astimezone(ZoneInfo(zone)))


def any_window(windows,instant,*,zone='UTC'):
    from itertools import islice
    rows=tuple(islice(windows,101))
    if len(rows)>100 or any(not isinstance(v,WeekdayWindow) for v in rows): raise ValueError('Invalid windows')
    return any(window_in_zone(v,instant,zone) for v in rows)


def all_windows(windows,instant,*,zone='UTC'):
    from itertools import islice
    rows=tuple(islice(windows,101))
    if not 1<=len(rows)<=100 or any(not isinstance(v,WeekdayWindow) for v in rows): raise ValueError('Invalid windows')
    return all(window_in_zone(v,instant,zone) for v in rows)


def restrict_weekdays(window,weekdays):
    days=window.weekdays.intersection(weekdays)
    return weekday_window(days,window.start,window.end) if days else None


def window_description(window):
    return {'weekdays':window_weekdays(window),'start':window.start.isoformat(),'end':window.end.isoformat(),'overnight':window.overnight,'seconds':window_seconds(window)}


def window_from_description(row):
    if not isinstance(row,dict) or not {'weekdays','start','end'}<=row.keys(): raise ValueError('Invalid description')
    return weekday_window(row['weekdays'],time.fromisoformat(row['start']),time.fromisoformat(row['end']))

def window_shift_days(window,days):
    if not isinstance(window,WeekdayWindow) or type(days) is not int: raise ValueError('Invalid shift')
    return weekday_window([(d+days)%7 for d in window.weekdays],window.start,window.end)

def window_with_times(window,start,end):
    return weekday_window(window_weekdays(window),start,end)

def window_add_weekdays(window,weekdays):
    return weekday_window((*window_weekdays(window),*weekdays),window.start,window.end)

def window_remove_weekdays(window,weekdays):
    return restrict_weekdays(window,window.weekdays.difference(weekdays))

def window_weekly_intervals(window):
    from datetime import timedelta,datetime,date
    window_weekdays(window)
    base=datetime.combine(date(2000,1,1),time())
    start=datetime.combine(base.date(),window.start)-base
    end=datetime.combine(base.date(),window.end)-base
    week=timedelta(days=7);rows=[]
    for day in sorted(window.weekdays):
        a=timedelta(days=day)+start;b=timedelta(days=day+int(window.overnight))+end
        if b>week: rows.extend(((a,week),(timedelta(0),b-week)))
        else: rows.append((a,b))
    return tuple(sorted(rows))

def window_overlaps(left,right):
    return any(a<d and c<b for a,b in window_weekly_intervals(left) for c,d in window_weekly_intervals(right))

def window_disjoint(left,right):
    return not window_overlaps(left,right)

def window_contains_window(outer,inner):
    rows=window_weekly_intervals(outer)
    return all(any(a<=c and d<=b for a,b in rows) for c,d in window_weekly_intervals(inner))

def window_matching(windows,instant,*,zone='UTC'):
    from itertools import islice
    rows=tuple(islice(windows,101))
    if len(rows)>100 or any(not isinstance(v,WeekdayWindow) for v in rows): raise ValueError('Invalid windows')
    return tuple(v for v in rows if window_in_zone(v,instant,zone))

def window_conflicts(windows):
    from itertools import islice
    rows=tuple(islice(windows,101))
    if len(rows)>100 or any(not isinstance(v,WeekdayWindow) for v in rows): raise ValueError('Invalid windows')
    return tuple((i,j) for i,a in enumerate(rows) for j,b in enumerate(rows[i+1:],i+1) if window_overlaps(a,b))
