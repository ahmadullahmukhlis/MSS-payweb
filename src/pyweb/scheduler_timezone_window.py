from datetime import datetime,time
from zoneinfo import ZoneInfo
from itertools import islice

class ExecutionWindow:
    def __init__(self,timezone,start,end,*,weekdays=range(7)):
        self.zone=ZoneInfo(timezone)
        try:raw=tuple(islice(weekdays,8))
        except TypeError as exc:raise ValueError("Invalid weekdays") from exc
        if not 1<=len(raw)<=7 or any(type(d) is not int or not 0<=d<=6 for d in raw) or len(set(raw))!=len(raw) or not isinstance(start,time) or not isinstance(end,time) or start.tzinfo is not None or end.tzinfo is not None or start==end:raise ValueError("Invalid execution window")
        self.days=frozenset(raw)
        self.start,self.end=start,end
    def allows(self,instant):
        if not isinstance(instant,datetime) or instant.utcoffset() is None:raise ValueError("Aware datetime required")
        local=instant.astimezone(self.zone)
        t=local.time()
        day=local.weekday()
        if self.start<self.end:return day in self.days and self.start<=t<self.end
        return (day in self.days and t>=self.start) or ((day-1)%7 in self.days and t<self.end)

    def local_instant(self,instant):
        if not isinstance(instant,datetime) or instant.utcoffset() is None:raise ValueError("Aware datetime required")
        return instant.astimezone(self.zone)

    def crosses_midnight(self):
        return self.start>self.end

    def active_weekdays(self):
        return tuple(sorted(self.days))

    def nominal_duration_seconds(self):
        def seconds(t):return t.hour*3600+t.minute*60+t.second+t.microsecond/1000000
        return (seconds(self.end)-seconds(self.start))%86400

    def opening_weekday(self,instant):
        local=self.local_instant(instant)
        if not self.allows(instant):return None
        return (local.weekday()-1)%7 if self.crosses_midnight() and local.time()<self.end else local.weekday()

    def active_day(self,instant):
        return self.opening_weekday(instant)

    def filter_instants(self,instants,maximum=1000):
        from itertools import islice
        if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid budget")
        values=list(islice(instants,maximum+1))
        if len(values)>maximum:raise ValueError("Window inspection budget exceeded")
        return tuple(i for i in values if self.allows(i))

    def first_allowed(self,instants,maximum=1000):
        return next(iter(self.filter_instants(instants,maximum)),None)

    def window_report(self,instant):
        local=self.local_instant(instant)
        return {"local":local.isoformat(),"allowed":self.allows(instant),"opening_weekday":self.opening_weekday(instant)}

    def with_weekdays(self,weekdays):
        return ExecutionWindow(self.zone.key,self.start,self.end,weekdays=weekdays)

    def with_hours(self,start,end):
        return ExecutionWindow(self.zone.key,start,end,weekdays=self.days)
