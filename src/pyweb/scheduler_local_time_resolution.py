from datetime import datetime,timezone
from zoneinfo import ZoneInfo

def resolve_local_time(local,zone,*,ambiguous="earliest"):
    if not isinstance(local,datetime) or local.tzinfo is not None or ambiguous not in ("earliest","latest","reject"):
        raise ValueError("Invalid local time policy")
    tz=ZoneInfo(zone)
    candidates=set()
    for fold in (0,1):
        instant=local.replace(tzinfo=tz,fold=fold).astimezone(timezone.utc)
        if instant.astimezone(tz).replace(tzinfo=None)==local:
            candidates.add(instant)
    if not candidates: raise ValueError("Nonexistent local time")
    if len(candidates)>1 and ambiguous=="reject": raise ValueError("Ambiguous local time")
    return max(candidates) if ambiguous=="latest" else min(candidates)


def local_candidates(local,zone):
    if not isinstance(local,datetime) or local.tzinfo is not None: raise ValueError('Expected naive datetime')
    tz=ZoneInfo(zone);result=set()
    for fold in (0,1):
        instant=local.replace(tzinfo=tz,fold=fold).astimezone(timezone.utc)
        if instant.astimezone(tz).replace(tzinfo=None)==local: result.add(instant)
    return tuple(sorted(result))


def local_time_status(local,zone):
    return {0:'nonexistent',1:'unique',2:'ambiguous'}[len(local_candidates(local,zone))]


def is_ambiguous(local,zone):
    return local_time_status(local,zone)=='ambiguous'


def is_nonexistent(local,zone):
    return local_time_status(local,zone)=='nonexistent'


def local_time_report(local,zone):
    values=local_candidates(local,zone)
    return {'status':{0:'nonexistent',1:'unique',2:'ambiguous'}[len(values)],'candidates':values}


def shift_nonexistent(local,zone,*,direction=1,max_minutes=180):
    from datetime import timedelta
    if type(direction) is not int or direction not in (-1,1) or type(max_minutes) is not int or not 1<=max_minutes<=1440: raise ValueError('Invalid shift')
    for i in range(max_minutes+1):
        candidate=local+timedelta(minutes=i*direction)
        values=local_candidates(candidate,zone)
        if values: return values[0]
    raise ValueError('No valid local time in bounds')


def localize_with_policy(local,zone,*,ambiguous='earliest',nonexistent='reject'):
    if ambiguous not in ('earliest','latest','reject') or nonexistent not in ('reject','forward','backward'): raise ValueError('Invalid resolution policy')
    if is_nonexistent(local,zone) and nonexistent!='reject': return shift_nonexistent(local,zone,direction=1 if nonexistent=='forward' else -1)
    return resolve_local_time(local,zone,ambiguous=ambiguous)


def resolve_local_batch(locals_,zone,*,maximum=1000,**policy):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid maximum')
    rows=tuple(islice(locals_,maximum+1))
    if len(rows)>maximum: raise ValueError('Too many local times')
    return tuple(localize_with_policy(v,zone,**policy) for v in rows)


def local_day_bounds(day,zone):
    from datetime import date,time,timedelta
    if type(day) is not date: raise ValueError('Expected date')
    return tuple(localize_with_policy(datetime.combine(d,time()),zone,nonexistent='forward') for d in (day,day+timedelta(days=1)))


def local_day_seconds(day,zone):
    a,b=local_day_bounds(day,zone)
    return int((b-a).total_seconds())

def local_interval(start,end,zone,**policy):
    if not isinstance(start,datetime) or not isinstance(end,datetime) or start.tzinfo is not None or end.tzinfo is not None or start>=end: raise ValueError("Invalid local interval")
    a,b=(localize_with_policy(v,zone,**policy) for v in (start,end))
    if a>=b: raise ValueError("Invalid resolved interval")
    return a,b

def local_interval_seconds(start,end,zone,**policy):
    a,b=local_interval(start,end,zone,**policy)
    return (b-a).total_seconds()

def local_daily_schedule(start,clock,zone,count,**policy):
    from datetime import date,time,timedelta
    if type(start) is not date or not isinstance(clock,time) or clock.tzinfo is not None or type(count) is not int or not 0<=count<=1000: raise ValueError("Invalid daily schedule")
    return tuple(localize_with_policy(datetime.combine(start+timedelta(days=i),clock),zone,**policy) for i in range(count))

def local_weekly_schedule(start,clock,zone,weekdays,*,days=30,**policy):
    from datetime import date,time,timedelta
    if type(start) is not date or not isinstance(clock,time) or clock.tzinfo is not None or not isinstance(weekdays,(list,tuple)) or not weekdays or any(type(d) is not int or not 0<=d<=6 for d in weekdays) or type(days) is not int or not 0<=days<=3660: raise ValueError("Invalid weekly schedule")
    return tuple(localize_with_policy(datetime.combine(d,clock),zone,**policy) for i in range(days) for d in [start+timedelta(days=i)] if d.weekday() in weekdays)

def local_monthly_schedule(start,clock,zone,count,*,clamp=True,**policy):
    from datetime import date,time
    from .calendar_month_boundaries import month_days
    if type(start) is not date or not isinstance(clock,time) or clock.tzinfo is not None or type(count) is not int or not 0<=count<=1200 or type(clamp) is not bool: raise ValueError("Invalid monthly schedule")
    result=[]
    for i in range(count):
        y,m=divmod(start.year*12+start.month-1+i,12); first=date(y,m+1,1); last=month_days(first)
        if start.day>last and not clamp: continue
        result.append(localize_with_policy(datetime.combine(first.replace(day=min(start.day,last)),clock),zone,**policy))
    return tuple(result)

def local_schedule_next(instants,after):
    if not isinstance(after,datetime) or after.utcoffset() is None: raise ValueError("Aware instant required")
    values=tuple(instants)
    if any(not isinstance(v,datetime) or v.utcoffset() is None for v in values): raise ValueError("Aware schedule required")
    return min((v for v in values if v>after),default=None)

def local_schedule_between(instants,start,end):
    if not all(isinstance(v,datetime) and v.utcoffset() is not None for v in (start,end)) or start>=end: raise ValueError("Invalid interval")
    rows=tuple(instants)
    if any(not isinstance(v,datetime) or v.utcoffset() is None for v in rows): raise ValueError("Aware schedule required")
    return tuple(v for v in rows if start<=v<end)

def local_offset_seconds(instant,zone):
    if not isinstance(instant,datetime) or instant.utcoffset() is None: raise ValueError("Aware instant required")
    return int(instant.astimezone(ZoneInfo(zone)).utcoffset().total_seconds())

def local_schedule_transitions(instants,zone):
    rows=tuple(instants); offsets=[local_offset_seconds(v,zone) for v in rows]
    return tuple({"instant":rows[i],"before":offsets[i-1],"after":offsets[i]} for i in range(1,len(rows)) if offsets[i]!=offsets[i-1])

def local_schedule_utc_dates(instants):
    rows=tuple(instants)
    if any(not isinstance(v,datetime) or v.utcoffset() is None for v in rows): raise ValueError("Aware schedule required")
    return tuple(v.astimezone(timezone.utc).date() for v in rows)
