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

