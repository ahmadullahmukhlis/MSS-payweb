import time
from math import isfinite

class RequestTiming:
    def __init__(self,app,*,observe,clock=time.monotonic):
        if not callable(app) or not callable(observe) or not callable(clock):raise TypeError("Expected callable timing configuration")
        from inspect import iscoroutinefunction
        if iscoroutinefunction(observe):raise TypeError("Expected synchronous timing observer")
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
                        from .orm_tools import sync_call
                        sync_call(self.observe,{"method":scope.get("method"),"route":getattr(route,"path","unknown"),"status":status,"completed":completed,"elapsed_ms":elapsed})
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
        from threading import RLock
        if type(limit) is not int or not 1<=limit<=10000:
            raise ValueError("Invalid recorder limit")
        self.rows=deque(maxlen=limit)
        self.dropped=0
        self._lock=RLock()

    def __call__(self,row):
        valid=validate_observation(row)
        validated={k:valid.get(k) for k in ("method","route","status","completed","elapsed_ms")}
        if len(validated["route"])>512 or validated["method"] is not None and len(validated["method"])>32:
            raise ValueError("Metric label too long")
        with self._lock:
            if len(self.rows)==self.rows.maxlen:
                self.dropped+=1
            self.rows.append(validated)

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
        return {**timing_report(rows),"dropped":dropped}

def completed_observations(rows):
    return tuple(r for r in validate_observations(rows) if r["completed"])

def failed_observations(rows):
    return tuple(r for r in validate_observations(rows) if r["status"] is None or r["status"]>=500 or not r["completed"])

def method_reports(rows):
    groups={}
    for row in validate_observations(rows): groups.setdefault(row["method"],[]).append(row)
    return {k:timing_report(v) for k,v in groups.items()}

def latency_extremes(rows):
    values=[r["elapsed_ms"] for r in validate_observations(rows)]
    return {"min_ms":min(values),"max_ms":max(values)} if values else {"min_ms":None,"max_ms":None}

def timing_success_rate(rows):
    rows=validate_observations(rows)
    return (len(rows)-len(failed_observations(rows)))/len(rows) if rows else None

def timing_slo(rows,*,maximum_ms,target):
    if type(maximum_ms) not in (float,int) or not isfinite(maximum_ms) or maximum_ms<0 or type(target) not in (float,int) or not 0<=target<=1: raise ValueError("Invalid SLO")
    rows=validate_observations(rows)
    good=sum(r["completed"] and r["status"] is not None and r["status"]<500 and r["elapsed_ms"]<=maximum_ms for r in rows)
    ratio=good/len(rows) if rows else None
    return {"total":len(rows),"good":good,"ratio":ratio,"met":ratio>=target if ratio is not None else None}

def route_slo(rows,*,maximum_ms,target):
    groups={}
    for row in validate_observations(rows): groups.setdefault((row["method"],row["route"]),[]).append(row)
    return {k:timing_slo(v,maximum_ms=maximum_ms,target=target) for k,v in groups.items()}

def timing_histogram(rows,bounds):
    if not isinstance(bounds,(list,tuple)) or len(bounds)>100 or any(type(v) not in (float,int) or not isfinite(v) or v<0 for v in bounds) or any(a>=b for a,b in zip(bounds,bounds[1:])): raise ValueError("Invalid histogram bounds")
    from bisect import bisect_left
    counts=[0]*(len(bounds)+1)
    for row in validate_observations(rows): counts[bisect_left(bounds,row["elapsed_ms"])]+=1
    return tuple(zip((*bounds,None),counts))

def recorder_snapshot(recorder):
    if not isinstance(recorder,TimingRecorder):
        raise TypeError("Expected recorder")
    return recorder.snapshot()


def recorder_drain(recorder):
    if not isinstance(recorder,TimingRecorder):
        raise TypeError("Expected recorder")
    return recorder.drain()


class RollingRequestMetrics:
    """Bounded in-process timing observations using a monotonic clock."""
    def __init__(self,*,capacity=1000,window_seconds=300,clock=time.monotonic):
        from threading import RLock
        from collections import deque
        if type(capacity) is not int or not 1<=capacity<=10000 or type(window_seconds) not in (int,float) or not isfinite(window_seconds) or window_seconds<=0 or not callable(clock):raise ValueError("Invalid metrics policy")
        self.capacity=capacity;self.window_seconds=window_seconds;self.clock=clock
        self._rows=deque();self._lock=RLock();self._dropped=0;self._last=None

    def prune(self):
        with self._lock:
            now=self.clock()
            if type(now) not in (int,float) or not isfinite(now) or self._last is not None and now<self._last:raise ValueError("Invalid monotonic clock")
            self._last=now
            while self._rows and self._rows[0][0]<=now-self.window_seconds:self._rows.popleft()
            return now

    def observe(self,row):
        row=validate_observation(row)
        safe={k:row.get(k) for k in ("method","route","status","completed","elapsed_ms")}
        if len(safe["route"])>512 or safe["method"] is not None and len(safe["method"])>32:raise ValueError("Metric label too long")
        with self._lock:
            now=self.prune()
            if len(self._rows)>=self.capacity:self._rows.popleft();self._dropped+=1
            self._rows.append((now,safe))

    def snapshot(self):
        with self._lock:
            self.prune();return tuple(dict(v) for _,v in self._rows)

    def report(self):
        with self._lock:return {**timing_report(self.snapshot()),"dropped":self._dropped,"window_seconds":self.window_seconds}

    def routes(self):
        return route_reports(self.snapshot())

    def slo(self,*,maximum_ms,target):
        return timing_slo(self.snapshot(),maximum_ms=maximum_ms,target=target)

    def histogram(self,bounds):
        return timing_histogram(self.snapshot(),bounds)

    def reset(self):
        with self._lock:
            count=len(self._rows);self._rows.clear();self._dropped=0;return count

    def middleware(self,app):
        return RequestTiming(app,observe=self.observe,clock=self.clock)

    def endpoint(self,authorize,current_user):
        from fastapi import Depends,HTTPException,Response
        from .orm_tools import sync_call
        if not callable(authorize) or not callable(current_user):raise TypeError("Expected policy")
        def report(response:Response,user=Depends(current_user)):
            if user is None:raise HTTPException(401)
            if sync_call(authorize,user) is not True:raise HTTPException(403)
            response.headers["Cache-Control"]="no-store"
            data=self.report()
            data["statuses"]={str(k):v for k,v in data["statuses"].items()}
            return data
        return report


def timing_error_budget(rows,*,maximum_ms,target):
    """Measure bad events against an exact decimal service-level objective."""
    from fractions import Fraction
    if type(target) not in (int,float) or not isfinite(target) or not 0<target<=1:
        raise ValueError("Invalid objective")
    report=timing_slo(rows,maximum_ms=maximum_ms,target=target)
    total=report["total"]
    bad=total-report["good"]
    allowed=Fraction(total)*(1-Fraction(str(target)))
    whole=allowed.numerator//allowed.denominator
    return {**report,"bad":bad,"allowed_bad":whole,
            "remaining_bad":max(0,whole-bad),"exceeded":bad>whole,
            "burn_rate":float(Fraction(bad)/allowed) if allowed else None}
