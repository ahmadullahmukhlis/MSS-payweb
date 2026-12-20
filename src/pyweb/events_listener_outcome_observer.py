from time import monotonic

def listen_observed(events,name,listener,record,*,clock=monotonic):
    if not callable(listener) or not callable(record):raise TypeError("Callbacks required")
    def receive(payload):
        start=clock()
        outcome="failed"
        try:
            result=listener(payload)
            outcome="completed"
            return result
        finally:
            try:record({"event":name,"outcome":outcome,"seconds":max(0,clock()-start)})
            except Exception:pass
    events.listen(name,receive)
    return receive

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
        if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid limit")
        self.rows=deque(maxlen=limit);self.dropped=0
    def __call__(self,row):
        item=dict(validate_outcome(row))
        if len(self.rows)==self.rows.maxlen:self.dropped+=1
        self.rows.append(item)
    def report(self):
        return {**outcome_report(tuple(self.rows)),"dropped":self.dropped}

