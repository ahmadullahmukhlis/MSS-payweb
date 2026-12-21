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


def observation_inventory(rows,*,maximum=100000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100000:raise ValueError('Invalid observation budget')
    rows=tuple(islice(rows,maximum+1))
    if len(rows)>maximum:raise ValueError('Observation budget exceeded')
    return tuple(validate_observation(v) for v in rows)


def observation_outcomes(rows):
    from collections import Counter
    return dict(Counter(v['outcome'] for v in observation_inventory(rows)))


def observation_latency_budget(rows,maximum_seconds):
    import math
    if type(maximum_seconds) not in (int,float) or not math.isfinite(maximum_seconds) or maximum_seconds<0:raise ValueError('Invalid latency budget')
    rows=observation_inventory(rows);within=sum(v['seconds']<=maximum_seconds and v['outcome']=='completed' for v in rows)
    return {'count':len(rows),'within':within,'outside':len(rows)-within,'ratio':within/len(rows) if rows else None}


def observation_slo(rows,*,maximum_seconds,target=.95,minimum=1):
    import math
    if type(target) not in (int,float) or not math.isfinite(target) or not 0<=target<=1 or type(minimum) is not int or minimum<1:raise ValueError('Invalid SLO')
    row=observation_latency_budget(rows,maximum_seconds)
    return {**row,'met':row['count']>=minimum and row['ratio']>=target}


def observation_slo_operations(rows,**options):
    rows=observation_inventory(rows)
    return {k:observation_slo(select_operation(rows,k),**options) for k in ('embed','complete')}


def observation_slo_gate(metrics,**options):
    snapshot=metrics.snapshot();report=observation_slo_operations(snapshot['rows'],**options)
    if snapshot['dropped'] or any(not v['met'] for v in report.values()):raise RuntimeError('Provider SLO not met or incomplete observations')
    return report


def observation_merge(*snapshots):
    if not 1<=len(snapshots)<=32:raise ValueError('Invalid snapshot count')
    rows=[];dropped=0
    for snapshot in snapshots:
        if not isinstance(snapshot,dict) or set(snapshot)!={'rows','dropped'} or type(snapshot['dropped']) is not int or snapshot['dropped']<0:raise ValueError('Invalid snapshot')
        rows.extend(observation_inventory(snapshot['rows']))
        if len(rows)>100000:raise ValueError('Observation budget exceeded')
        dropped+=snapshot['dropped']
    return {'rows':tuple(rows),'dropped':dropped}


def observation_histogram(rows,boundaries):
    from bisect import bisect_left
    import math
    if not isinstance(boundaries,(list,tuple)) or not 1<=len(boundaries)<=100 or any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in boundaries) or any(a>=b for a,b in zip(boundaries,boundaries[1:])):raise ValueError('Invalid boundaries')
    counts=[0]*(len(boundaries)+1)
    for row in observation_inventory(rows):counts[bisect_left(boundaries,row['seconds'])]+=1
    return tuple(counts)


def observation_average(rows):
    from math import fsum
    rows=observation_inventory(rows)
    return fsum(v['seconds']/len(rows) for v in rows) if rows else None


def observation_public_report(rows):
    rows=observation_inventory(rows)
    return {'count':len(rows),'outcomes':observation_outcomes(rows),'average_seconds':observation_average(rows),'p95_seconds':latency_percentile(rows,95)}
