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

def validate_sample(row):
    import math
    if not isinstance(row,dict) or row.get("operation") not in ("get","put","forget") or row.get("status") not in ("completed","failed") or type(row.get("seconds")) not in (int,float) or not math.isfinite(row["seconds"]) or row["seconds"]<0:raise ValueError("Invalid observation")
    return {k:row[k] for k in ("operation","status","seconds")}

class CacheMetrics:
    def __init__(self,capacity=1000):
        from collections import deque
        from threading import RLock
        if type(capacity) is not int or not 1<=capacity<=100000:raise ValueError("Invalid capacity")
        self._rows=deque(maxlen=capacity);self._lock=RLock();self.dropped=0
    def record(self,row):
        row=validate_sample(row)
        with self._lock:
            if len(self._rows)==self._rows.maxlen:self.dropped+=1
            self._rows.append(row)
    def snapshot(self):
        with self._lock:return tuple(dict(row) for row in self._rows)
    def clear(self):
        with self._lock:
            self._rows.clear();self.dropped=0

def observed_metrics(cache,*,capacity=1000,clock=monotonic):
    metrics=CacheMetrics(capacity)
    return ObservedCache(cache,metrics.record,clock=clock),metrics

def operation_samples(rows,operation):
    if operation not in ("get","put","forget"):raise ValueError("Invalid operation")
    return tuple(r for raw in rows if (r:=validate_sample(raw))["operation"]==operation)

def failure_ratio(rows):
    rows=tuple(validate_sample(r) for r in rows)
    return sum(r["status"]=="failed" for r in rows)/len(rows) if rows else 0.0

def latency_percentile(rows,percentile):
    import math
    if type(percentile) not in (int,float) or not 0<percentile<=100:raise ValueError("Invalid percentile")
    values=sorted(validate_sample(r)["seconds"] for r in rows)
    return values[math.ceil(percentile*len(values)/100)-1] if values else None

def operation_report(rows,operation):
    rows=operation_samples(rows,operation)
    return {"count":len(rows),"failure_ratio":failure_ratio(rows),"p95":latency_percentile(rows,95)}

def metrics_report(metrics):
    rows=metrics.snapshot()
    return {op:operation_report(rows,op) for op in ("get","put","forget")}

def budget_violations(report,*,max_p95=1,max_failure_ratio=0):
    import math
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in (max_p95,max_failure_ratio)) or max_p95<0 or not 0<=max_failure_ratio<=1:raise ValueError("Invalid limits")
    return tuple(op for op,r in report.items() if (r["p95"] is not None and r["p95"]>max_p95) or r["failure_ratio"]>max_failure_ratio)

def require_metrics_budget(metrics,**limits):
    report=metrics_report(metrics)
    if budget_violations(report,**limits):raise RuntimeError("Cache metrics budget exceeded")
    return report
