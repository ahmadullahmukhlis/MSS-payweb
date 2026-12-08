from datetime import datetime,time
from zoneinfo import ZoneInfo

class ExecutionWindow:
    def __init__(self,timezone,start,end,*,weekdays=range(7)):
        self.zone=ZoneInfo(timezone)
        self.days=frozenset(weekdays)
        if not self.days or not self.days<=set(range(7)) or not isinstance(start,time) or not isinstance(end,time) or start.tzinfo or end.tzinfo or start==end:raise ValueError("Invalid execution window")
        self.start,self.end=start,end
    def allows(self,instant):
        if not isinstance(instant,datetime) or instant.utcoffset() is None:raise ValueError("Aware datetime required")
        local=instant.astimezone(self.zone)
        t=local.time()
        day=local.weekday()
        if self.start<self.end:return day in self.days and self.start<=t<self.end
        return (day in self.days and t>=self.start) or ((day-1)%7 in self.days and t<self.end)
