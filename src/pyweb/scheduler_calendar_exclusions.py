"""Timezone-aware schedule exclusions."""
from datetime import datetime,date,timezone
from zoneinfo import ZoneInfo
from itertools import islice
def _dates(values):
    rows=list(islice(values,3661))
    if len(rows)>3660 or any(type(v) is not date for v in rows): raise ValueError("Invalid calendar dates")
    return frozenset(rows)
class CalendarGuard:
    def __init__(self,callback,*,zone="UTC",weekdays=range(7),excluded=(),included=(),clock=None):
        if not callable(callback) or (clock is not None and not callable(clock)): raise TypeError("Calendar callbacks required")
        self.callback=callback
        self.zone=ZoneInfo(zone)
        days=list(islice(weekdays,8))
        if len(days)>7 or any(type(x) is not int or not 0<=x<=6 for x in days): raise ValueError("Invalid weekday")
        self.days=frozenset(days)
        self.excluded=_dates(excluded)
        self.included=_dates(included)
        self.clock=clock or (lambda:datetime.now(timezone.utc))
    def permits(self,now):
        if not isinstance(now,datetime) or now.tzinfo is None or now.utcoffset() is None: raise ValueError("Aware datetime required")
        local=now.astimezone(self.zone)
        return local.date() not in self.excluded and (local.weekday() in self.days or local.date() in self.included)
    def __call__(self):
        if self.permits(self.clock()): return self.callback()
        return None


    def local_date(self,now):
        if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError("Aware datetime required")
        return now.astimezone(self.zone).date()

    def permits_date(self,day):
        from datetime import date
        if type(day) is not date:raise ValueError("Expected calendar date")
        return day not in self.excluded and (day.weekday() in self.days or day in self.included)

    def denial_reasons(self,now):
        day=self.local_date(now)
        return tuple(reason for condition,reason in ((day.weekday() not in self.days and day not in self.included,"weekday"),(day in self.excluded,"excluded_date")) if condition)

    def next_permitted_date(self,day,*,maximum=366):
        from datetime import timedelta,date
        if type(day) is not date or type(maximum) is not int or not 1<=maximum<=3660:raise ValueError("Invalid search")
        for offset in range(1,maximum+1):
            candidate=day+timedelta(days=offset)
            if self.permits_date(candidate):return candidate
        return None

    def previous_permitted_date(self,day,*,maximum=366):
        from datetime import timedelta,date
        if type(day) is not date or type(maximum) is not int or not 1<=maximum<=3660:raise ValueError("Invalid search")
        for offset in range(1,maximum+1):
            candidate=day-timedelta(days=offset)
            if self.permits_date(candidate):return candidate
        return None

    def permitted_dates(self,start,end):
        from datetime import timedelta,date
        if type(start) is not date or type(end) is not date or not 0<=(end-start).days<=3660:raise ValueError("Invalid range")
        return tuple(start+timedelta(days=i) for i in range((end-start).days+1) if self.permits_date(start+timedelta(days=i)))

    def excluded_dates(self,start,end):
        from datetime import date
        if type(start) is not date or type(end) is not date or start>end:raise ValueError("Invalid range")
        return tuple(sorted(d for d in self.excluded if start<=d<=end))

    def with_exclusions(self,days):
        from datetime import date
        days=_dates(days)
        if any(type(day) is not date for day in days):raise ValueError("Invalid excluded date")
        return CalendarGuard(self.callback,zone=self.zone.key,weekdays=self.days,excluded=self.excluded.union(days),included=self.included,clock=self.clock)

    def with_weekdays(self,weekdays):
        return CalendarGuard(self.callback,zone=self.zone.key,weekdays=weekdays,excluded=self.excluded,included=self.included,clock=self.clock)

    def describe(self):
        return {"timezone":self.zone.key,"weekdays":sorted(self.days),"excluded":[d.isoformat() for d in sorted(self.excluded)]}

    def with_inclusions(self,days):
        return CalendarGuard(self.callback,zone=self.zone.key,weekdays=self.days,excluded=self.excluded,included=self.included|_dates(days),clock=self.clock)

    def without_exclusions(self,days):
        return CalendarGuard(self.callback,zone=self.zone.key,weekdays=self.days,excluded=self.excluded-_dates(days),included=self.included,clock=self.clock)

    def without_inclusions(self,days):
        return CalendarGuard(self.callback,zone=self.zone.key,weekdays=self.days,excluded=self.excluded,included=self.included-_dates(days),clock=self.clock)

    def with_zone(self,zone):
        return CalendarGuard(self.callback,zone=zone,weekdays=self.days,excluded=self.excluded,included=self.included,clock=self.clock)

    def with_clock(self,clock):
        return CalendarGuard(self.callback,zone=self.zone.key,weekdays=self.days,excluded=self.excluded,included=self.included,clock=clock)

    def with_callback(self,callback):
        return CalendarGuard(callback,zone=self.zone.key,weekdays=self.days,excluded=self.excluded,included=self.included,clock=self.clock)

    def denied_dates(self,start,end):
        from datetime import timedelta
        if type(start) is not date or type(end) is not date or not 0<=(end-start).days<=3660: raise ValueError('Invalid range')
        return tuple(d for i in range((end-start).days+1) if not self.permits_date(d:=start+timedelta(days=i)))

    def count_permitted(self,start,end):
        return len(self.permitted_dates(start,end))

    def decision(self,now):
        day=self.local_date(now)
        return {'date':day.isoformat(),'allowed':self.permits(now),'reasons':self.denial_reasons(now)}

    def run_at(self,now):
        from .orm_tools import sync_call
        return sync_call(self.callback) if self.permits(now) else None
