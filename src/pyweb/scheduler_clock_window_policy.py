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

def window_minutes(*,start_hour,end_hour,start_minute=0,end_minute=0):
    a,b,_=_policy(start_hour,end_hour,start_minute,end_minute,'UTC')
    return (b-a)%1440

def window_minute_indices(**policy):
    a,b,_=_policy(policy.get('start_hour'),policy.get('end_hour'),policy.get('start_minute',0),policy.get('end_minute',0),'UTC')
    return tuple((a+i)%1440 for i in range((b-a)%1440))

def utc_minute_bounds(now,*,start_hour,end_hour,start_minute=0,end_minute=0):
    from datetime import timedelta
    policy=dict(start_hour=start_hour,end_hour=end_hour,start_minute=start_minute,end_minute=end_minute)
    if not within_window(now,**policy): return None
    current=now.astimezone(timezone.utc);start=current.replace(hour=start_hour,minute=start_minute,second=0,microsecond=0)
    if start>current: start-=timedelta(days=1)
    return start,start+timedelta(minutes=window_minutes(**policy))

def utc_next_minute_opening(now,*,start_hour,end_hour,start_minute=0,end_minute=0):
    from datetime import timedelta
    within_window(now,start_hour=start_hour,end_hour=end_hour,start_minute=start_minute,end_minute=end_minute)
    current=now.astimezone(timezone.utc);start=current.replace(hour=start_hour,minute=start_minute,second=0,microsecond=0)
    return start if start>current else start+timedelta(days=1)

def utc_minute_seconds_until_open(now,**policy):
    if within_window(now,**policy): return 0
    return (utc_next_minute_opening(now,**policy)-now.astimezone(timezone.utc)).total_seconds()

def utc_minute_seconds_until_close(now,**policy):
    bounds=utc_minute_bounds(now,**policy)
    return None if bounds is None else (bounds[1]-now.astimezone(timezone.utc)).total_seconds()

def utc_minute_window_report(now,**policy):
    return {'allowed':within_window(now,**policy),'opens_in':utc_minute_seconds_until_open(now,**policy),'closes_in':utc_minute_seconds_until_close(now,**policy)}

def minute_window_overlaps(left,right):
    if not isinstance(left,dict) or not isinstance(right,dict): raise ValueError('Invalid windows')
    return bool(set(window_minute_indices(**left))&set(window_minute_indices(**right)))

def minute_window_contains(outer,inner):
    if not isinstance(outer,dict) or not isinstance(inner,dict): raise ValueError('Invalid windows')
    return set(window_minute_indices(**inner))<=set(window_minute_indices(**outer))

def utc_minute_window_can_finish(now,estimate,**policy):
    from datetime import timedelta
    if not isinstance(estimate,timedelta) or estimate<timedelta(0): raise ValueError('Invalid estimate')
    bounds=utc_minute_bounds(now,**policy)
    return bounds is not None and now.astimezone(timezone.utc)+estimate<=bounds[1]

def utc_window_inventory(windows):
    if not isinstance(windows,(list,tuple)) or not 1<=len(windows)<=100 or any(not isinstance(v,dict) or not {'start_hour','end_hour'}<=v.keys() or not v.keys()<={'start_hour','end_hour','start_minute','end_minute'} for v in windows):raise ValueError('Invalid UTC windows')
    return tuple(dict(v) for v in windows if window_minutes(**v)>0)

def utc_window_union_minutes(windows):
    return tuple(sorted({minute for p in utc_window_inventory(windows) for minute in window_minute_indices(**p)}))

def utc_window_union_contains(windows,instant):
    if instant.utcoffset() is None:raise ValueError('Aware clock required')
    now=instant.astimezone(timezone.utc)
    return now.hour*60+now.minute in utc_window_union_minutes(windows)

def utc_window_union_bounds(windows,instant):
    if not utc_window_union_contains(windows,instant):return None
    from datetime import timedelta
    minutes=set(utc_window_union_minutes(windows));now=instant.astimezone(timezone.utc)
    if len(minutes)==1440:return None
    base=now.replace(second=0,microsecond=0);index=base.hour*60+base.minute;left=right=0
    while (index-left-1)%1440 in minutes:left+=1
    while (index+right+1)%1440 in minutes:right+=1
    return base-timedelta(minutes=left),base+timedelta(minutes=right+1)

def utc_window_union_next(windows,instant):
    from datetime import timedelta
    if instant.utcoffset() is None:raise ValueError('Aware clock required')
    now=instant.astimezone(timezone.utc)
    if utc_window_union_contains(windows,now):return now
    minutes=utc_window_union_minutes(windows);index=now.hour*60+now.minute
    delta=min((v-index)%1440 for v in minutes)
    return now.replace(second=0,microsecond=0)+timedelta(minutes=delta)

def utc_window_union_can_finish(windows,instant,estimate):
    from datetime import timedelta
    if not isinstance(estimate,timedelta) or estimate<timedelta(0):raise ValueError('Invalid estimate')
    if not utc_window_union_contains(windows,instant):return False
    bounds=utc_window_union_bounds(windows,instant)
    return bounds is None or instant.astimezone(timezone.utc)+estimate<=bounds[1]

def utc_window_union_report(windows,instant):
    allowed=utc_window_union_contains(windows,instant)
    return {'allowed':allowed,'minutes':len(utc_window_union_minutes(windows)),'next':utc_window_union_next(windows,instant),'bounds':utc_window_union_bounds(windows,instant)}

def utc_window_union_require(windows,instant,estimate):
    if not utc_window_union_can_finish(windows,instant,estimate):raise RuntimeError('Execution window insufficient')
    return instant

def utc_window_union_exclusions(windows,excluded):
    return tuple(sorted(set(utc_window_union_minutes(windows))-set(utc_window_union_minutes(excluded))))

def utc_window_union_task(callback,windows,estimate,*,clock):
    from .orm_tools import sync_call
    if not callable(callback) or not callable(clock):raise TypeError('Expected callbacks')
    windows=utc_window_inventory(windows)
    def run():
        instant=sync_call(clock)
        if utc_window_union_can_finish(windows,instant,estimate):return sync_call(callback)
    return run


def utc_window_union_async_task(callback,windows,estimate,*,clock,on_skip=None):
    """Check the current window before invoking an awaitable task."""
    from datetime import timedelta
    from inspect import isawaitable
    if not callable(callback) or not callable(clock) or on_skip is not None and not callable(on_skip):
        raise TypeError("Expected callbacks")
    windows=utc_window_inventory(windows)
    if not isinstance(estimate,timedelta) or estimate<timedelta(0):
        raise ValueError("Invalid estimate")
    async def run():
        instant=clock()
        if isawaitable(instant):instant=await instant
        if utc_window_union_can_finish(windows,instant,estimate):
            value=callback()
        elif on_skip is not None:
            value=on_skip(instant)
        else:return None
        return await value if isawaitable(value) else value
    return run
