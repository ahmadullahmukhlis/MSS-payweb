from time import monotonic
class ObservedProvider:
    def __init__(self,provider,record,*,clock=monotonic):
        if not callable(record):raise TypeError("Recorder required")
        self.provider,self.record,self.clock=provider,record,clock
    def _run(self,operation,value):
        start=self.clock()
        outcome="failed"
        try:
            result=getattr(self.provider,operation)(value)
            outcome="completed"
            return result
        finally:
            try:self.record({"operation":operation,"outcome":outcome,"seconds":max(0,self.clock()-start)})
            except Exception:pass
    def embed(self,text):return self._run("embed",text)
    def complete(self,messages):return self._run("complete",messages)

def validate_observation(row):
    import math
    if not isinstance(row,dict) or row.get("operation") not in ("embed","complete") or row.get("outcome") not in ("completed","failed") or type(row.get("seconds")) not in (int,float) or not math.isfinite(row["seconds"]) or row["seconds"]<0:raise ValueError("Invalid observation")
    return {k:row[k] for k in ("operation","outcome","seconds")}

class ProviderMetrics:
    def __init__(self,capacity=1000):
        from collections import deque
        from threading import Lock
        if type(capacity) is not int or not 1<=capacity<=100000:raise ValueError("Invalid capacity")
        self._rows=deque(maxlen=capacity);self._lock=Lock();self._dropped=0
    def record(self,row):
        row=validate_observation(row)
        with self._lock:
            if len(self._rows)==self._rows.maxlen:self._dropped+=1
            self._rows.append(row)
    def snapshot(self):
        with self._lock:return {"rows":tuple(dict(r) for r in self._rows),"dropped":self._dropped}
    def clear(self):
        with self._lock:self._rows.clear();self._dropped=0

def observe_provider(provider,*,capacity=1000,clock=monotonic):
    metrics=ProviderMetrics(capacity)
    return ObservedProvider(provider,metrics.record,clock=clock),metrics

def select_operation(rows,operation):
    if operation not in ("embed","complete"):raise ValueError("Invalid operation")
    return tuple(r for raw in rows if (r:=validate_observation(raw))["operation"]==operation)

def failure_fraction(rows):
    rows=tuple(validate_observation(r) for r in rows)
    return sum(r["outcome"]=="failed" for r in rows)/len(rows) if rows else 0.0

def latency_percentile(rows,percentile):
    import math
    if type(percentile) not in (int,float) or not 0<percentile<=100:raise ValueError("Invalid percentile")
    values=sorted(validate_observation(r)["seconds"] for r in rows)
    return values[math.ceil(percentile*len(values)/100)-1] if values else None

def operation_report(rows,operation):
    rows=select_operation(rows,operation)
    return {"count":len(rows),"failure_fraction":failure_fraction(rows),"p95":latency_percentile(rows,95)}

def provider_report(metrics):
    snapshot=metrics.snapshot()
    return {"dropped":snapshot["dropped"],"operations":{op:operation_report(snapshot["rows"],op) for op in ("embed","complete")}}

def budget_violations(report,*,max_p95=5,max_failure_fraction=.05):
    import math
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in (max_p95,max_failure_fraction)) or max_p95<0 or not 0<=max_failure_fraction<=1:raise ValueError("Invalid budgets")
    return tuple(op for op,r in report["operations"].items() if (r["p95"] is not None and r["p95"]>max_p95) or r["failure_fraction"]>max_failure_fraction)

def require_provider_budget(metrics,**limits):
    report=provider_report(metrics)
    if budget_violations(report,**limits):raise RuntimeError("Provider budget exceeded")
    return report
