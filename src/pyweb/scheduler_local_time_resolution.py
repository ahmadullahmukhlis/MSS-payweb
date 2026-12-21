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

