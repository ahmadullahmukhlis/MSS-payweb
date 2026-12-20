from datetime import datetime,timezone
from zoneinfo import ZoneInfo

def _policy(start_hour,end_hour,start_minute,end_minute,zone):
    if any(type(h) is not int or not 0<=h<=23 for h in (start_hour,end_hour)) or any(type(m) is not int or not 0<=m<=59 for m in (start_minute,end_minute)):raise ValueError("Invalid window")
    start,end=start_hour*60+start_minute,end_hour*60+end_minute
    if start==end:raise ValueError("Invalid window")
    if not isinstance(zone,str) or not 1<=len(zone)<=128:raise ValueError("Invalid timezone")
    return start,end,ZoneInfo(zone)

def within_window(now,*,start_hour,end_hour,start_minute=0,end_minute=0,zone="UTC"):
    start,end,tz=_policy(start_hour,end_hour,start_minute,end_minute,zone)
    if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError("Timezone-aware datetime required")
    local=now.astimezone(tz)
    minute=local.hour*60+local.minute
    return start<=minute<end if start<end else minute>=start or minute<end

def windowed_task(callback,*,start_hour,end_hour,start_minute=0,end_minute=0,zone="UTC",clock=lambda:datetime.now(timezone.utc)):
    if not callable(callback) or not callable(clock):raise ValueError("Invalid task")
    policy=dict(start_hour=start_hour,end_hour=end_hour,start_minute=start_minute,end_minute=end_minute,zone=zone)
    _policy(**policy)
    def run():
        if within_window(clock(),**policy):return callback()
    return run

def window_hours(start_hour,end_hour):
    within_window(datetime(2000,1,1,tzinfo=timezone.utc),start_hour=start_hour,end_hour=end_hour)
    return tuple((start_hour+i)%24 for i in range((end_hour-start_hour)%24))

def window_duration(start_hour,end_hour):
    return len(window_hours(start_hour,end_hour))*3600

def window_bounds(now,*,start_hour,end_hour):
    from datetime import timedelta
    if not within_window(now,start_hour=start_hour,end_hour=end_hour):return None
    utc=now.astimezone(timezone.utc)
    start=utc.replace(hour=start_hour,minute=0,second=0,microsecond=0)
    if start>utc:start-=timedelta(days=1)
    return start,start+timedelta(seconds=window_duration(start_hour,end_hour))

def next_opening(now,*,start_hour,end_hour):
    from datetime import timedelta
    within_window(now,start_hour=start_hour,end_hour=end_hour)
    utc=now.astimezone(timezone.utc)
    start=utc.replace(hour=start_hour,minute=0,second=0,microsecond=0)
    return start if start>utc else start+timedelta(days=1)

def seconds_until_open(now,**window):
    if within_window(now,**window):return 0
    return (next_opening(now,**window)-now.astimezone(timezone.utc)).total_seconds()

def seconds_until_close(now,**window):
    bounds=window_bounds(now,**window)
    return None if bounds is None else (bounds[1]-now.astimezone(timezone.utc)).total_seconds()

def filter_window_instants(instants,*,start_hour,end_hour,limit=1000):
    from itertools import islice
    if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid limit")
    window_hours(start_hour,end_hour)
    values=list(islice(instants,limit+1))
    if len(values)>limit:raise ValueError("Too many instants")
    return tuple(i for i in values if within_window(i,start_hour=start_hour,end_hour=end_hour))

def window_report(now,**window):
    return {"allowed":within_window(now,**window),"opens_in":seconds_until_open(now,**window),"closes_in":seconds_until_close(now,**window)}

def require_window(now,**window):
    if not within_window(now,**window):raise RuntimeError("Outside execution window")
    return now

def windowed_task_with_skip(callback,*,on_skip,start_hour,end_hour,clock=lambda:datetime.now(timezone.utc)):
    window_hours(start_hour,end_hour)
    if not callable(callback) or not callable(on_skip):raise TypeError("Callbacks required")
    def run():
        now=clock();report=window_report(now,start_hour=start_hour,end_hour=end_hour)
        if report["allowed"]:return callback()
        on_skip(report)
    return run

