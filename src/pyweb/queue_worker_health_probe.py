from sqlalchemy import select,func
from .queue import Job
import time

def lease_health(queue,*,max_expired=0,clock=time.time):
    if type(max_expired) is not int or max_expired<0:raise ValueError("Invalid threshold")
    now=int(clock())
    with queue.db.transaction() as s:
        expired=s.scalar(select(func.count()).select_from(Job).where(Job.state=="running",Job.lease_until<=now))
        missing=s.scalar(select(func.count()).select_from(Job).where(Job.state=="running",Job.lease_until.is_(None)))
    return {"healthy":expired+missing<=max_expired,"expired":expired,"missing":missing}

def validate_health(result):
    if not isinstance(result,dict) or type(result.get("healthy")) is not bool or any(type(result.get(k)) is not int or result[k]<0 for k in ("expired","missing")):raise ValueError("Invalid health result")
    return result

def unhealthy_leases(result):
    result=validate_health(result)
    return result["expired"]+result["missing"]

def lease_budget_remaining(result,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid threshold")
    return max(0,maximum-unhealthy_leases(result))

def lease_budget_exceeded(result,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid threshold")
    return unhealthy_leases(result)>maximum

def require_healthy_leases(result):
    if not validate_health(result)["healthy"]:raise RuntimeError("Worker lease health failed")
    return result

def lease_report(queue,*,maximum=0,clock=time.time):
    result=lease_health(queue,max_expired=maximum,clock=clock)
    return {**result,"unhealthy":unhealthy_leases(result),"remaining":lease_budget_remaining(result,maximum)}

def lease_changes(previous,current):
    a=validate_health(previous);b=validate_health(current)
    return {k:b[k]-a[k] for k in ("expired","missing")}

def unhealthy_queues(results):
    return tuple(sorted(name for name,result in results.items() if not validate_health(result)["healthy"]))

def probe_queues(queues,*,maximum=0,clock=time.time):
    if not isinstance(queues,dict) or not 1<=len(queues)<=100 or any(not isinstance(n,str) or not n for n in queues):raise ValueError("Invalid queue selection")
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid threshold")
    return {n:lease_report(q,maximum=maximum,clock=clock) for n,q in queues.items()}

def fleet_health_report(results):
    return {"healthy":not unhealthy_queues(results),"unhealthy_queues":unhealthy_queues(results),"expired":sum(validate_health(r)["expired"] for r in results.values()),"missing":sum(r["missing"] for r in results.values())}

