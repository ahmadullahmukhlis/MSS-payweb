from sqlalchemy import select,func,case
from .queue import Job
import time
from math import isfinite
from itertools import islice

def lease_health(queue,*,max_expired=0,clock=time.time,names=None):
    if type(max_expired) is not int or max_expired<0 or not callable(clock):raise ValueError("Invalid threshold")
    stamp=clock()
    if type(stamp) not in (int,float) or not isfinite(stamp) or not 0<=stamp<2**31:raise ValueError("Invalid health clock")
    now=int(stamp)
    stmt=select(func.sum(case((Job.lease_until<=now,1),else_=0)),func.sum(case((Job.lease_until.is_(None),1),else_=0))).where(Job.state=="running")
    if names is not None:
        if isinstance(names,(str,bytes)):raise ValueError("Expected job names")
        names=tuple(islice(names,101))
        if not 1<=len(names)<=100 or any(not isinstance(n,str) or not n or len(n)>200 for n in names) or len(set(names))!=len(names):raise ValueError("Invalid job names")
        stmt=stmt.where(Job.name.in_(names))
    with queue.db.transaction() as s:expired,missing=s.execute(stmt).one()
    expired,missing=int(expired or 0),int(missing or 0)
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

def validate_fleet_health(results):
    if not isinstance(results,dict) or not 1<=len(results)<=100 or any(not isinstance(k,str) or not k for k in results): raise ValueError('Invalid fleet')
    return {k:dict(validate_health(v)) for k,v in results.items()}

def lease_healthy_queues(results):
    return tuple(sorted(k for k,v in validate_fleet_health(results).items() if v['healthy']))

def lease_fleet_unhealthy_count(results):
    return sum(unhealthy_leases(v) for v in validate_fleet_health(results).values())

def lease_fleet_require_budget(results,maximum):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid budget')
    rows=validate_fleet_health(results)
    if lease_fleet_unhealthy_count(rows)>maximum: raise RuntimeError('Fleet lease budget exceeded')
    return rows

def lease_fleet_changes(previous,current):
    a,b=map(validate_fleet_health,(previous,current))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changes':{k:lease_changes(a[k],b[k]) for k in sorted(a.keys()&b.keys())}}

def lease_fleet_recovered(previous,current):
    a,b=map(validate_fleet_health,(previous,current))
    return tuple(sorted(k for k in a.keys()&b.keys() if not a[k]['healthy'] and b[k]['healthy']))

def lease_fleet_regressed(previous,current):
    a,b=map(validate_fleet_health,(previous,current))
    return tuple(sorted(k for k in a.keys()&b.keys() if a[k]['healthy'] and not b[k]['healthy']))

def lease_fleet_require_healthy(results):
    rows=validate_fleet_health(results)
    for row in rows.values(): require_healthy_leases(row)
    return rows

def lease_ranked_queues(results):
    rows=validate_fleet_health(results)
    return tuple(sorted(rows,key=lambda k:(-unhealthy_leases(rows[k]),k)))

def lease_fleet_policy_report(results,*,maximum):
    rows=validate_fleet_health(results)
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid budget')
    count=lease_fleet_unhealthy_count(rows)
    return {**fleet_health_report(rows),'unhealthy_leases':count,'remaining':max(0,maximum-count),'within_budget':count<=maximum}
