from datetime import datetime,time
from zoneinfo import ZoneInfo
from itertools import islice

class ExecutionWindow:
    def __init__(self,timezone,start,end,*,weekdays=range(7)):
        self.zone=ZoneInfo(timezone)
        raw=tuple(islice(weekdays,8))
        if not 1<=len(raw)<=7 or any(type(d) is not int or not 0<=d<=6 for d in raw) or len(set(raw))!=len(raw) or not isinstance(start,time) or not isinstance(end,time) or start.tzinfo is not None or end.tzinfo is not None or start==end:raise ValueError("Invalid execution window")
        self.days=frozenset(raw)
        self.start,self.end=start,end
    def active_day(self,instant):
        if not isinstance(instant,datetime) or instant.utcoffset() is None:raise ValueError("Aware datetime required")
        local=instant.astimezone(self.zone)
        t=local.time()
        day=local.weekday()
        if self.start<self.end:return day if day in self.days and self.start<=t<self.end else None
        if day in self.days and t>=self.start:return day
        previous=(day-1)%7
        return previous if previous in self.days and t<self.end else None
    def allows(self,instant):return self.active_day(instant) is not None
