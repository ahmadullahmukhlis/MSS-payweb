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
