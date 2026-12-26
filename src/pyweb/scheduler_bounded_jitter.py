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

def jitter_deadline_plan(deadlines,instant,maximum_seconds):
    if not isinstance(deadlines,dict) or len(deadlines)>1000 or any(not isinstance(k,str) or not k or not isinstance(v,datetime) or v.utcoffset() is None for k,v in deadlines.items()): raise ValueError('Invalid deadlines')
    return {k:jitter_before(k,instant,v,maximum_seconds) for k,v in deadlines.items()}

def jitter_deadline_offsets(deadlines,instant,maximum_seconds):
    return {k:int((v-instant.astimezone(timezone.utc)).total_seconds()) for k,v in jitter_deadline_plan(deadlines,instant,maximum_seconds).items()}

def jitter_deadline_slack(deadlines,instant,maximum_seconds):
    return {k:(deadlines[k].astimezone(timezone.utc)-v).total_seconds() for k,v in jitter_deadline_plan(deadlines,instant,maximum_seconds).items()}

def jitter_verify_plan(plan,deadlines,instant,maximum_seconds):
    if not isinstance(plan,dict) or plan!=jitter_deadline_plan(deadlines,instant,maximum_seconds): raise ValueError('Jitter plan mismatch')
    return plan

def jitter_offset_histogram(names,instant,maximum_seconds):
    from collections import Counter
    plan=jitter_batch(names,instant,maximum_seconds)
    return dict(sorted(Counter(int((v-instant.astimezone(timezone.utc)).total_seconds()) for v in plan.values()).items()))

def jitter_max_concurrency(names,instant,maximum_seconds):
    return max(jitter_offset_histogram(names,instant,maximum_seconds).values(),default=0)

def jitter_require_concurrency(names,instant,maximum_seconds,*,capacity):
    if type(capacity) is not int or capacity<1: raise ValueError('Invalid capacity')
    plan=jitter_batch(names,instant,maximum_seconds)
    if jitter_max_concurrency(list(plan),instant,maximum_seconds)>capacity: raise ValueError('Jitter capacity exceeded')
    return plan

def jitter_minimum_offset(names,instant,maximum_seconds):
    return min(jitter_offset_histogram(names,instant,maximum_seconds),default=None)

def jitter_mean_offset(names,instant,maximum_seconds):
    from fractions import Fraction
    hist=jitter_offset_histogram(names,instant,maximum_seconds);count=sum(hist.values())
    return Fraction(sum(k*v for k,v in hist.items()),count) if count else None

def jitter_capacity_report(names,instant,maximum_seconds,*,capacity):
    if type(capacity) is not int or capacity<1: raise ValueError('Invalid capacity')
    hist=jitter_offset_histogram(names,instant,maximum_seconds);peak=max(hist.values(),default=0)
    return {'peak':peak,'capacity':capacity,'overloaded':tuple(k for k,v in hist.items() if v>capacity),'ready':peak<=capacity}

def jitter_capacity_plan(names,instant,maximum_seconds,*,capacity):
    if type(capacity) is not int or not 1<=capacity<=1000:raise ValueError('Invalid capacity')
    preferred=jitter_batch(names,instant,maximum_seconds);counts={};result={};rejected=[]
    for name,target in sorted(preferred.items(),key=lambda v:(v[1],v[0])):
        start=int((target-instant.astimezone(timezone.utc)).total_seconds())
        for offset in (*range(start,maximum_seconds+1),*range(start)):
            if counts.get(offset,0)<capacity:
                counts[offset]=counts.get(offset,0)+1;result[name]=instant.astimezone(timezone.utc)+timedelta(seconds=offset);break
        else:rejected.append(name)
    return {'scheduled':result,'rejected':tuple(rejected)}

def jitter_capacity_verify(plan,names,instant,maximum_seconds,*,capacity):
    from collections import Counter
    jitter_batch(names,instant,maximum_seconds)
    if type(capacity) is not int or capacity<1 or not isinstance(plan,dict) or set(plan)!={'scheduled','rejected'}:raise ValueError('Invalid plan')
    rows=plan['scheduled'];rejected=plan['rejected']
    if set(rows)&set(rejected) or set(rows)|set(rejected)!=set(names) or len(set(rejected))!=len(rejected):raise ValueError('Invalid inventory')
    if any(v.utcoffset() is None or not instant<=v<=instant+timedelta(seconds=maximum_seconds) for v in rows.values()) or any(n>capacity for n in Counter(rows.values()).values()):raise ValueError('Capacity violation')
    return plan

def jitter_capacity_require_complete(plan,names,instant,maximum_seconds,*,capacity):
    jitter_capacity_verify(plan,names,instant,maximum_seconds,capacity=capacity)
    if plan['rejected']:raise RuntimeError('Insufficient slots')
    return plan

def jitter_capacity_available(maximum_seconds,capacity):
    if type(maximum_seconds) is not int or not 0<=maximum_seconds<=86400 or type(capacity) is not int or not 1<=capacity<=1000:raise ValueError('Invalid capacity')
    return (maximum_seconds+1)*capacity

def jitter_capacity_required(count,maximum_seconds):
    jitter_capacity_available(maximum_seconds,1)
    if type(count) is not int or not 0<=count<=1000:raise ValueError('Invalid count')
    return (count+maximum_seconds)//(maximum_seconds+1)

def jitter_capacity_groups(plan):
    rows={}
    for k,v in plan['scheduled'].items():rows.setdefault(v,[]).append(k)
    return {k:tuple(v) for k,v in rows.items()}

def jitter_capacity_peak(plan):
    return max(map(len,jitter_capacity_groups(plan).values()),default=0)

def jitter_capacity_report_plan(plan):
    return {'scheduled':len(plan['scheduled']),'rejected':len(plan['rejected']),'peak':jitter_capacity_peak(plan)}

def jitter_capacity_offsets(plan,instant):
    if not isinstance(instant,datetime) or instant.utcoffset() is None:raise ValueError('Timezone required')
    start=instant.astimezone(timezone.utc)
    result={}
    for key,value in plan['scheduled'].items():
        if not isinstance(value,datetime) or value.utcoffset() is None:raise ValueError('Timezone required')
        result[key]=int((value.astimezone(timezone.utc)-start).total_seconds())
    return result

def jitter_capacity_admit(names,instant,maximum_seconds,*,capacity):
    plan=jitter_capacity_plan(names,instant,maximum_seconds,capacity=capacity)
    return jitter_capacity_require_complete(plan,names,instant,maximum_seconds,capacity=capacity)
