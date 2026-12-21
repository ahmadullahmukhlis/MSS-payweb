import hashlib
from datetime import datetime,timedelta,timezone

def jittered_run(name,instant,maximum_seconds):
    if not isinstance(name,str) or not name or len(name)>256 or instant.utcoffset() is None or type(maximum_seconds) is not int or not 0<=maximum_seconds<=86400:
        raise ValueError("Invalid jitter parameters")
    instant=instant.astimezone(timezone.utc)
    digest=hashlib.sha256((name+"\\0"+instant.isoformat()).encode()).digest()
    offset=int.from_bytes(digest[:8],"big")%(maximum_seconds+1)
    return instant+timedelta(seconds=offset)


def jitter_before(name,instant,deadline,maximum_seconds):
    if instant.utcoffset() is None or deadline.utcoffset() is None:raise ValueError("Timezone required")
    if type(maximum_seconds) is not int or not 0<=maximum_seconds<=86400:raise ValueError("Invalid jitter budget")
    remaining=(deadline.astimezone(timezone.utc)-instant.astimezone(timezone.utc)).total_seconds()
    if remaining<0:raise ValueError("Deadline precedes scheduled instant")
    return jittered_run(name,instant,min(maximum_seconds,int(remaining)))

def jitter_offset(name,instant,maximum_seconds):
    return int((jittered_run(name,instant,maximum_seconds)-instant.astimezone(timezone.utc)).total_seconds())

def jitter_batch(names,instant,maximum_seconds):
    if not isinstance(names,(list,tuple)) or len(names)>1000 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names): raise ValueError('Invalid task selection')
    return {n:jittered_run(n,instant,maximum_seconds) for n in names}

def jitter_series(name,instants,maximum_seconds):
    if not isinstance(instants,(list,tuple)) or len(instants)>1000: raise ValueError('Invalid schedule inventory')
    return tuple(jittered_run(name,t,maximum_seconds) for t in instants)

def jitter_window(name,instant,earliest,deadline,maximum_seconds):
    if any(v.utcoffset() is None for v in (instant,earliest,deadline)): raise ValueError('Timezone required')
    a=max(instant.astimezone(timezone.utc),earliest.astimezone(timezone.utc))
    return jitter_before(name,a,deadline,maximum_seconds)

def jitter_report(name,instant,maximum_seconds):
    actual=jittered_run(name,instant,maximum_seconds)
    return {'scheduled':instant.astimezone(timezone.utc),'actual':actual,'offset_seconds':int((actual-instant.astimezone(timezone.utc)).total_seconds())}

def jitter_before_many(names,instant,deadline,maximum_seconds):
    if not isinstance(names,(list,tuple)) or len(names)>1000 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names): raise ValueError('Invalid tasks')
    return {n:jitter_before(n,instant,deadline,maximum_seconds) for n in names}

def jitter_sorted(names,instant,maximum_seconds):
    return tuple(sorted(jitter_batch(names,instant,maximum_seconds).items(),key=lambda row:(row[1],row[0])))

def jitter_collisions(names,instant,maximum_seconds):
    groups={}
    for name,stamp in jitter_sorted(names,instant,maximum_seconds): groups.setdefault(stamp,[]).append(name)
    return {k:tuple(v) for k,v in groups.items() if len(v)>1}

def jitter_spread(names,instant,maximum_seconds):
    values=tuple(jitter_batch(names,instant,maximum_seconds).values())
    return (max(values)-min(values)).total_seconds() if values else 0

def require_jitter_budget(name,instant,actual,maximum_seconds):
    if actual.utcoffset() is None: raise ValueError('Timezone required')
    expected=jittered_run(name,instant,maximum_seconds)
    if expected!=actual.astimezone(timezone.utc): raise ValueError('Schedule jitter mismatch')
    return actual
