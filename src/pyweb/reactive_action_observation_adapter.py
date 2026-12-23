from time import monotonic
def observed_action(handler,record,*,component,action,clock=monotonic):
    if not callable(handler) or not callable(record) or not component or not action:raise ValueError("Invalid observer")
    def run(user,data):
        start=clock()
        status="failed"
        try:
            value=handler(user,data)
            status="completed"
            return value
        finally:
            try:record({"component":component,"action":action,"status":status,"seconds":max(0,clock()-start)})
            except Exception:pass
    return run

import re,math

def observation_identity(component,action):
    if any(not isinstance(v,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}",v) for v in (component,action)):
        raise ValueError("Invalid action identity")
    return component,action

def observation_time(clock):
    if not callable(clock): raise TypeError("Clock required")
    value=clock()
    if type(value) not in (int,float) or not math.isfinite(value): raise ValueError("Invalid clock")
    return float(value)

def observation_event(component,action,status,seconds):
    observation_identity(component,action)
    if status not in ("completed","failed","cancelled") or type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds<0:
        raise ValueError("Invalid observation")
    return {"component":component,"action":action,"status":status,"seconds":float(seconds)}

def strict_observed_action(handler,record,*,component,action,clock=monotonic):
    from .orm_tools import sync_call
    observation_identity(component,action)
    if not callable(handler) or not callable(record) or not callable(clock): raise TypeError("Invalid observer")
    def run(user,data):
        start=observation_time(clock);status="failed"
        try:
            value=sync_call(handler,user,data);status="completed";return value
        finally:
            try: sync_call(record,observation_event(component,action,status,max(0,observation_time(clock)-start)))
            except Exception: pass
    return run

def observed_async_action(handler,record,*,component,action,clock=monotonic):
    import asyncio
    from inspect import isawaitable,iscoroutinefunction
    observation_identity(component,action)
    if not iscoroutinefunction(handler) or not callable(record) or not callable(clock): raise TypeError("Invalid observer")
    async def run(user,data):
        start=observation_time(clock);status="failed"
        try:
            value=await handler(user,data);status="completed";return value
        except asyncio.CancelledError:
            status="cancelled";raise
        finally:
            try:
                value=record(observation_event(component,action,status,max(0,observation_time(clock)-start)))
                if isawaitable(value): await value
            except Exception: pass
    return run

def observation_validate(event):
    if not isinstance(event,dict) or set(event)!={"component","action","status","seconds"}:
        raise ValueError("Invalid observation")
    return observation_event(event["component"],event["action"],event["status"],event["seconds"])

def observation_batch(events,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid budget")
    rows=tuple(islice(events,maximum+1))
    if len(rows)>maximum: raise ValueError("Observation budget exceeded")
    return tuple(observation_validate(v) for v in rows)

def observation_summary(events,*,maximum=1000):
    rows=observation_batch(events,maximum=maximum)
    return {"count":len(rows),"completed":sum(r["status"]=="completed" for r in rows),"failed":sum(r["status"]=="failed" for r in rows),"cancelled":sum(r["status"]=="cancelled" for r in rows),"seconds":math.fsum(r["seconds"] for r in rows)}

def observation_by_action(events,*,maximum=1000):
    result={}
    for row in observation_batch(events,maximum=maximum): result.setdefault((row["component"],row["action"]),[]).append(row)
    return {key:observation_summary(rows,maximum=maximum) for key,rows in result.items()}

def observation_slow_actions(events,threshold,*,maximum=1000):
    if type(threshold) not in (int,float) or not math.isfinite(threshold) or threshold<0:
        raise ValueError("Invalid threshold")
    return tuple(row for row in observation_batch(events,maximum=maximum) if row["seconds"]>=threshold)
