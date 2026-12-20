from time import monotonic
class ObservedCache:
    def __init__(self,cache,record,*,clock=monotonic):
        if not callable(record):raise TypeError("Recorder required")
        self.cache,self.record,self.clock=cache,record,clock
    def _run(self,operation,*args,**kwargs):
        start=self.clock()
        status="failed"
        try:
            result=getattr(self.cache,operation)(*args,**kwargs)
            status="completed"
            return result
        finally:
            try:self.record({"operation":operation,"status":status,"seconds":max(0,self.clock()-start)})
            except Exception:pass
    def get(self,key,default=None):return self._run("get",key,default)
    def put(self,key,value,ttl=60):return self._run("put",key,value,ttl)
    def forget(self,key):return self._run("forget",key)

def validate_record(row):
    import math
    if not isinstance(row,dict) or row.get("operation") not in ("get","put","forget") or row.get("status") not in ("completed","failed") or type(row.get("seconds")) not in (int,float) or not math.isfinite(row["seconds"]) or row["seconds"]<0:raise ValueError("Invalid cache observation")
    return row

def validate_records(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>10000:raise ValueError("Invalid sample budget")
    return tuple(validate_record(r) for r in rows)

def operation_counts(rows):
    from collections import Counter
    return dict(Counter(r["operation"] for r in validate_records(rows)))

def failure_counts(rows):
    from collections import Counter
    return dict(Counter(r["operation"] for r in validate_records(rows) if r["status"]=="failed"))

def mean_latency(rows):
    from statistics import mean
    rows=validate_records(rows)
    return mean(r["seconds"] for r in rows) if rows else None

def percentile_latency(rows,percentile):
    import math
    if type(percentile) not in (int,float) or not 0<percentile<=100:raise ValueError("Invalid percentile")
    values=sorted(r["seconds"] for r in validate_records(rows))
    return values[math.ceil(len(values)*percentile/100)-1] if values else None

def slow_operations(rows,threshold):
    import math
    if type(threshold) not in (int,float) or not math.isfinite(threshold) or threshold<0:raise ValueError("Invalid threshold")
    return tuple(r for r in validate_records(rows) if r["seconds"]>=threshold)

def observation_report(rows):
    rows=validate_records(rows);failures=failure_counts(rows)
    return {"count":len(rows),"operations":operation_counts(rows),"failures":failures,"mean":mean_latency(rows),"p95":percentile_latency(rows,95),"failure_ratio":sum(failures.values())/len(rows) if rows else None}

def per_operation_reports(rows):
    groups={}
    for row in validate_records(rows):groups.setdefault(row["operation"],[]).append(row)
    return {name:observation_report(items) for name,items in groups.items()}

class CacheRecorder:
    def __init__(self,limit=1000):
        from collections import deque
        if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid limit")
        self.rows=deque(maxlen=limit);self.dropped=0
    def __call__(self,row):
        row=dict(validate_record(row))
        if len(self.rows)==self.rows.maxlen:self.dropped+=1
        self.rows.append(row)
    def report(self):
        return {**observation_report(tuple(self.rows)),"dropped":self.dropped}

