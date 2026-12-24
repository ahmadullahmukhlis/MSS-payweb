from time import monotonic

def listen_observed(events,name,listener,record,*,clock=monotonic):
    receive=observed_callback(name,listener,record,clock=clock)
    events.listen(name,receive)
    return receive

def _stamp(clock):
    import math
    try:
        value=clock()
        if type(value) in (int,float) and math.isfinite(value):
            return value
    except Exception:
        pass
    return None

def _observation(name,outcome,start,clock):
    import math
    end=_stamp(clock)
    if start is None or end is None or end<start:
        return None
    duration=end-start
    if not math.isfinite(duration):
        return None
    return {"event":name,"outcome":outcome,"seconds":duration}

def validate_outcome(row):
    import math
    if not isinstance(row,dict) or not isinstance(row.get("event"),str) or not row["event"] or row.get("outcome") not in ("completed","failed") or type(row.get("seconds")) not in (int,float) or not math.isfinite(row["seconds"]) or row["seconds"]<0:raise ValueError("Invalid observation")
    return row

def validate_outcomes(rows):
    if not isinstance(rows,(tuple,list)) or len(rows)>10000:raise ValueError("Invalid observation budget")
    return tuple(validate_outcome(r) for r in rows)

def event_counts(rows):
    from collections import Counter
    return dict(Counter(r["event"] for r in validate_outcomes(rows)))

def outcome_counts(rows):
    from collections import Counter
    return dict(Counter(r["outcome"] for r in validate_outcomes(rows)))

def failed_events(rows):
    return tuple(sorted({r["event"] for r in validate_outcomes(rows) if r["outcome"]=="failed"}))

def mean_seconds(rows):
    from statistics import mean
    rows=validate_outcomes(rows)
    return mean(r["seconds"] for r in rows) if rows else None

def slow_listeners(rows,threshold):
    import math
    if type(threshold) not in (int,float) or not math.isfinite(threshold) or threshold<0:raise ValueError("Invalid threshold")
    return tuple(r for r in validate_outcomes(rows) if r["seconds"]>=threshold)

def outcome_report(rows):
    rows=validate_outcomes(rows);counts=outcome_counts(rows)
    return {"count":len(rows),"counts":counts,"mean_seconds":mean_seconds(rows),"failure_ratio":counts.get("failed",0)/len(rows) if rows else None}

def event_reports(rows):
    groups={}
    for r in validate_outcomes(rows):groups.setdefault(r["event"],[]).append(r)
    return {name:outcome_report(items) for name,items in groups.items()}

class OutcomeRecorder:
    def __init__(self,limit=1000):
        from collections import deque
        from threading import RLock
        if type(limit) is not int or not 1<=limit<=10000:
            raise ValueError("Invalid limit")
        self.rows=deque(maxlen=limit)
        self.dropped=0
        self._lock=RLock()

    def __call__(self,row):
        validated=validate_outcome(row)
        item={k:validated[k] for k in ("event","outcome","seconds")}
        if len(item["event"])>200:
            raise ValueError("Event label exceeds limit")
        with self._lock:
            if len(self.rows)==self.rows.maxlen:
                self.dropped+=1
            self.rows.append(item)

    def snapshot(self):
        with self._lock:
            return tuple(dict(row) for row in self.rows)

    def drain(self):
        with self._lock:
            result={"rows":self.snapshot(),"dropped":self.dropped}
            self.rows.clear()
            self.dropped=0
            return result

    def report(self):
        with self._lock:
            rows=self.snapshot()
            dropped=self.dropped
        return {**outcome_report(rows),"dropped":dropped}

def observed_callback(name,listener,record,*,clock=monotonic):
    from .orm_tools import sync_call
    if not isinstance(name,str) or not name or not all(callable(v) for v in (listener,record,clock)): raise ValueError("Invalid callbacks")
    def receive(payload):
        start=_stamp(clock);outcome="failed"
        try:
            result=sync_call(listener,payload);outcome="completed";return result
        finally:
            try:
                row=_observation(name,outcome,start,clock)
                if row is not None:sync_call(record,row)
            except Exception: pass
    return receive

def observed_async_callback(name,listener,record,*,clock=monotonic):
    from inspect import isawaitable
    if not isinstance(name,str) or not name or not all(callable(v) for v in (listener,record,clock)): raise ValueError("Invalid callbacks")
    async def receive(payload):
        start=_stamp(clock);outcome="failed"
        try:
            result=listener(payload);result=await result if isawaitable(result) else result
            outcome="completed";return result
        finally:
            try:
                row=_observation(name,outcome,start,clock)
                if row is not None:
                    v=record(row)
                    if isawaitable(v): await v
            except Exception: pass
    return receive

def listen_observed_async(events,name,listener,record,**options):
    receive=observed_async_callback(name,listener,record,**options)
    events.listen(name,receive)
    return receive

def outcome_percentile(rows,percentile):
    import math
    if type(percentile) not in (int,float) or not 0<percentile<=100: raise ValueError("Invalid percentile")
    values=sorted(r["seconds"] for r in validate_outcomes(rows))
    return values[math.ceil(len(values)*percentile/100)-1] if values else None

def outcome_filter(rows,*,event=None,outcome=None):
    if outcome is not None and outcome not in ("completed","failed"): raise ValueError("Invalid outcome")
    return tuple(dict(r) for r in validate_outcomes(rows) if (event is None or r["event"]==event) and (outcome is None or r["outcome"]==outcome))

def outcome_failure_rate(rows):
    return outcome_report(rows)["failure_ratio"]

def outcome_latency_report(rows):
    rows=validate_outcomes(rows)
    return {"mean":mean_seconds(rows),"p50":outcome_percentile(rows,50),"p95":outcome_percentile(rows,95),"maximum":max((r["seconds"] for r in rows),default=None)}

def outcome_require_slo(rows,*,max_failure_rate,max_p95,minimum=1):
    import math
    if type(minimum) is not int or minimum<1 or type(max_failure_rate) not in (int,float) or not 0<=max_failure_rate<=1 or type(max_p95) not in (int,float) or not math.isfinite(max_p95) or max_p95<0: raise ValueError("Invalid SLO")
    report=outcome_report(rows);p95=outcome_percentile(rows,95)
    if report["count"]<minimum or report["failure_ratio"]>max_failure_rate or p95>max_p95: raise ValueError("Listener SLO failed")
    return {**report,"p95":p95}

def outcome_compare(before,after):
    a,b=map(outcome_report,(before,after))
    return {"count_change":b["count"]-a["count"],"failure_change":None if a["failure_ratio"] is None or b["failure_ratio"] is None else b["failure_ratio"]-a["failure_ratio"]}

def outcome_event_latency(rows):
    groups={}
    for row in validate_outcomes(rows): groups.setdefault(row["event"],[]).append(row)
    return {k:outcome_latency_report(v) for k,v in groups.items()}
