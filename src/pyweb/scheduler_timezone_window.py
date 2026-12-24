from datetime import datetime,time,timezone,date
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

def wall_candidates(zone,day,clock):
    from datetime import timezone
    if not isinstance(zone,ZoneInfo) or type(day) is not date or not isinstance(clock,time) or clock.tzinfo is not None: raise ValueError('Invalid wall time')
    wall=datetime.combine(day,clock)
    values=set()
    for fold in (0,1):
        candidate=wall.replace(tzinfo=zone,fold=fold).astimezone(timezone.utc)
        if candidate.astimezone(zone).replace(tzinfo=None)==wall: values.add(candidate)
    return tuple(sorted(values))

def resolve_wall(zone,day,clock,*,ambiguous='earliest',nonexistent='skip'):
    if ambiguous not in ('earliest','latest','raise') or nonexistent not in ('skip','raise'): raise ValueError('Invalid DST policy')
    values=wall_candidates(zone,day,clock)
    if not values:
        if nonexistent=='raise': raise ValueError('Nonexistent wall time')
        return None
    if len(values)>1 and ambiguous=='raise': raise ValueError('Ambiguous wall time')
    return values[-1] if ambiguous=='latest' else values[0]

def window_bounds(window,day,*,ambiguous='earliest',nonexistent='skip'):
    from datetime import timedelta
    if type(day) is not date:raise ValueError('Expected opening date')
    if day.weekday() not in window.days: return None
    start=resolve_wall(window.zone,day,window.start,ambiguous=ambiguous,nonexistent=nonexistent)
    end=resolve_wall(window.zone,day+timedelta(days=int(window.crosses_midnight())),window.end,ambiguous=ambiguous,nonexistent=nonexistent)
    return (start,end) if start is not None and end is not None and start<end else None

def window_intervals(window,start_day,days,**policy):
    from datetime import timedelta
    if type(days) is not int or not 1<=days<=366: raise ValueError('Invalid interval budget')
    return tuple(v for i in range(days) if (v:=window_bounds(window,start_day+timedelta(days=i),**policy)) is not None)

def window_next_open(window,instant,*,days=14,**policy):
    local=window.local_instant(instant)
    instant=instant.astimezone(timezone.utc)
    return next((a for a,b in window_intervals(window,local.date(),days,**policy) if a>instant),None)

def window_current_interval(window,instant,**policy):
    from datetime import timedelta
    local=window.local_instant(instant)
    instant=instant.astimezone(timezone.utc)
    return next((v for v in window_intervals(window,local.date()-timedelta(days=1),2,**policy) if v[0]<=instant<v[1]),None)

def window_next_close(window,instant,**policy):
    v=window_current_interval(window,instant,**policy)
    return None if v is None else v[1]

def window_duration(window,day,**policy):
    v=window_bounds(window,day,**policy)
    return 0 if v is None else (v[1]-v[0]).total_seconds()

def window_remaining(window,instant,**policy):
    end=window_next_close(window,instant,**policy)
    return 0 if end is None else (end-instant.astimezone(timezone.utc)).total_seconds()

def window_overlap(window,start,end,*,days=366,**policy):
    from datetime import timedelta
    local=window.local_instant(start);window.local_instant(end)
    start,end=start.astimezone(timezone.utc),end.astimezone(timezone.utc)
    if end<=start: raise ValueError('Invalid range')
    span=(window.local_instant(end).date()-local.date()).days+2
    if span>days: raise ValueError('Range budget exceeded')
    return tuple((max(a,start),min(b,end)) for a,b in window_intervals(window,local.date()-timedelta(days=1),span,**policy) if max(a,start)<min(b,end))
