import time
from math import isfinite

class RequestTiming:
    def __init__(self,app,*,observe,clock=time.monotonic):
        if not callable(app) or not callable(observe) or not callable(clock):raise TypeError("Expected callable timing configuration")
        self.app,self.observe,self.clock=app,observe,clock
    def _stamp(self):
        try:
            value=self.clock()
            if type(value) in (int,float) and isfinite(value):return value
        except Exception:pass
        return None
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":return await self.app(scope,receive,send)
        start=self._stamp()
        status=None;completed=False
        async def wrapped(message):
            nonlocal status,completed
            await send(message)
            if message["type"]=="http.response.start":status=message["status"]
            if message["type"]=="http.response.body" and not message.get("more_body",False):completed=True
        try:return await self.app(scope,receive,wrapped)
        finally:
            end=self._stamp()
            if start is not None and end is not None:
                try:
                    elapsed=max(0,end-start)*1000
                    if isfinite(elapsed):
                        route=scope.get("route")
                        self.observe({"method":scope.get("method"),"route":getattr(route,"path","unknown"),"status":status,"completed":completed,"elapsed_ms":elapsed})
                except Exception:pass

def validate_observation(row):
    import math
    if not isinstance(row,dict) or row.get("method") is not None and not isinstance(row["method"],str) or not isinstance(row.get("route"),str) or row.get("status") is not None and (type(row["status"]) is not int or not 100<=row["status"]<=599) or type(row.get("completed")) is not bool or type(row.get("elapsed_ms")) not in (int,float) or not math.isfinite(row["elapsed_ms"]) or row["elapsed_ms"]<0:raise ValueError("Invalid timing observation")
    return row

def validate_observations(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>10000:raise ValueError("Invalid observation budget")
    return tuple(validate_observation(row) for row in rows)

def mean_latency(rows):
    from statistics import mean
    values=[r["elapsed_ms"] for r in validate_observations(rows)]
    return mean(values) if values else None

def percentile_latency(rows,percentile):
    import math
    if type(percentile) not in (int,float) or not 0<percentile<=100:raise ValueError("Invalid percentile")
    values=sorted(r["elapsed_ms"] for r in validate_observations(rows))
    return values[math.ceil(len(values)*percentile/100)-1] if values else None

def status_counts(rows):
    from collections import Counter
    return dict(Counter(r["status"] for r in validate_observations(rows)))

def incomplete_count(rows):
    return sum(not r["completed"] for r in validate_observations(rows))

def slow_requests(rows,threshold_ms):
    import math
    if type(threshold_ms) not in (int,float) or not math.isfinite(threshold_ms) or threshold_ms<0:raise ValueError("Invalid threshold")
    return tuple(r for r in validate_observations(rows) if r["elapsed_ms"]>=threshold_ms)

def timing_report(rows):
    rows=validate_observations(rows)
    return {"count":len(rows),"mean_ms":mean_latency(rows),"p95_ms":percentile_latency(rows,95),"statuses":status_counts(rows),"incomplete":incomplete_count(rows)}

def route_reports(rows):
    groups={}
    for row in validate_observations(rows):groups.setdefault((row["method"],row["route"]),[]).append(row)
    return {key:timing_report(group) for key,group in groups.items()}

class TimingRecorder:
    def __init__(self,limit=1000):
        from collections import deque
        if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid recorder limit")
        self.rows=deque(maxlen=limit)
        self.dropped=0
    def __call__(self,row):
        validated=dict(validate_observation(row))
        if len(self.rows)==self.rows.maxlen:self.dropped+=1
        self.rows.append(validated)
    def report(self):
        return {**timing_report(tuple(self.rows)),"dropped":self.dropped}

