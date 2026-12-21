from time import monotonic
from math import isfinite

def observed_callback(callback,record,*,name,clock=monotonic):
    if not callable(callback) or not callable(record) or not callable(clock) or not isinstance(name,str) or not 1<=len(name)<=200 or not name.strip():raise ValueError("Invalid observer")
    def stamp():
        try:
            value=clock()
            if type(value) in (float,int) and isfinite(value):return value
        except Exception:pass
        return None
    def run(*args,**kwargs):
        start=stamp()
        status="failed"
        try:
            result=callback(*args,**kwargs)
            status="completed"
            return result
        finally:
            end=stamp()
            if start is not None and end is not None:
                try:
                    elapsed=end-start
                    if isfinite(elapsed):record({"name":name,"status":status,"duration_seconds":max(0,elapsed)})
                except Exception:pass
    return run

def validate_observations(rows):
    import math
    if not isinstance(rows,(list,tuple)) or len(rows)>10000:raise ValueError("Invalid observation selection")
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get("name"),str) or not row["name"] or row.get("status") not in ("completed","failed") or type(row.get("duration_seconds")) not in (int,float) or not math.isfinite(row["duration_seconds"]) or row["duration_seconds"]<0:raise ValueError("Invalid observation")
    return rows

def duration_samples(rows,name=None):
    return tuple(r["duration_seconds"] for r in validate_observations(rows) if name is None or r["name"]==name)

def mean_duration(rows,name=None):
    from statistics import mean
    values=duration_samples(rows,name)
    return mean(values) if values else None

def max_duration(rows,name=None):
    return max(duration_samples(rows,name),default=None)

def percentile_duration(rows,percentile,*,name=None):
    import math
    if type(percentile) not in (int,float) or not 0<percentile<=100:raise ValueError("Invalid percentile")
    values=sorted(duration_samples(rows,name))
    return values[math.ceil(percentile*len(values)/100)-1] if values else None

def slow_callbacks(rows,threshold):
    import math
    if type(threshold) not in (int,float) or not math.isfinite(threshold) or threshold<0:raise ValueError("Invalid threshold")
    return tuple(r for r in validate_observations(rows) if r["duration_seconds"]>=threshold)

def callback_status_counts(rows):
    from collections import Counter
    return dict(Counter(r["status"] for r in validate_observations(rows)))

def callback_latency_report(rows):
    return {"count":len(validate_observations(rows)),"mean":mean_duration(rows),"maximum":max_duration(rows),"p95":percentile_duration(rows,95),"statuses":callback_status_counts(rows)}

def latency_by_name(rows):
    groups={}
    for row in validate_observations(rows):groups.setdefault(row["name"],[]).append(row)
    return {name:callback_latency_report(items) for name,items in groups.items()}

def require_latency_budget(rows,threshold):
    if slow_callbacks(rows,threshold):raise RuntimeError("Callback latency budget exceeded")
    return True

def observed_async_callback(callback,record,*,name,clock=monotonic):
    import inspect
    if not callable(callback) or not callable(record) or not callable(clock) or not isinstance(name,str) or not 1<=len(name)<=200 or not name.strip(): raise ValueError('Invalid observer')
    def stamp():
        try:
            value=clock()
            return value if type(value) in (int,float) and isfinite(value) else None
        except Exception: return None
    async def run(*args,**kwargs):
        start=stamp();status='failed'
        try:
            result=callback(*args,**kwargs)
            if inspect.isawaitable(result): result=await result
            status='completed';return result
        finally:
            end=stamp()
            if start is not None and end is not None and isfinite(end-start):
                try:
                    result=record({'name':name,'status':status,'duration_seconds':max(0,end-start)})
                    if inspect.isawaitable(result): await result
                except Exception: pass
    return run

def callback_total_duration(rows,*,name=None):
    from math import fsum
    return fsum(duration_samples(rows,name))

def callback_failure_ratio(rows):
    from fractions import Fraction
    rows=validate_observations(rows)
    return Fraction(sum(v['status']=='failed' for v in rows),len(rows)) if rows else None

def callback_latency_bounds(rows,*,name=None):
    values=duration_samples(rows,name)
    return (min(values),max(values)) if values else None

def callback_select_status(rows,status):
    if status not in ('completed','failed'): raise ValueError('Invalid status')
    return tuple(dict(v) for v in validate_observations(rows) if v['status']==status)

def callback_latency_slo(rows,*,maximum,target):
    if type(maximum) not in (int,float) or not isfinite(maximum) or maximum<0 or type(target) not in (int,float) or not 0<=target<=1: raise ValueError('Invalid SLO')
    rows=validate_observations(rows);good=sum(v['status']=='completed' and v['duration_seconds']<=maximum for v in rows);ratio=good/len(rows) if rows else None
    return {'count':len(rows),'good':good,'ratio':ratio,'met':ratio>=target if ratio is not None else None}

def callback_latency_slo_by_name(rows,**policy):
    groups={}
    for v in validate_observations(rows): groups.setdefault(v['name'],[]).append(v)
    return {k:callback_latency_slo(v,**policy) for k,v in groups.items()}

def callback_require_slo(rows,**policy):
    r=callback_latency_slo(rows,**policy)
    if r['met'] is not True: raise RuntimeError('Latency objective not met')
    return r

def callback_latency_histogram(rows,bounds):
    from bisect import bisect_left
    if not isinstance(bounds,(tuple,list)) or len(bounds)>100 or any(type(v) not in (int,float) or not isfinite(v) or v<0 for v in bounds) or any(a>=b for a,b in zip(bounds,bounds[1:])): raise ValueError('Invalid histogram')
    counts=[0]*(len(bounds)+1)
    for v in duration_samples(rows): counts[bisect_left(bounds,v)]+=1
    return tuple(zip((*bounds,None),counts))

def callback_latency_delta(before,after):
    a,b=mean_duration(before),mean_duration(after)
    return None if a is None or b is None else b-a
