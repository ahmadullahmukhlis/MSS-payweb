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

def lease_health_sample(result,stamp):
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid observation timestamp")
    result=validate_health(result)
    return {"stamp":stamp,"healthy":result["healthy"],"expired":result["expired"],"missing":result["missing"]}

def lease_health_history(samples,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid sample budget")
    rows=tuple(islice(samples,maximum+1))
    if len(rows)>maximum:raise ValueError("Too many samples")
    result=tuple(lease_health_sample(r,r["stamp"]) for r in rows)
    if any(a["stamp"]>=b["stamp"] for a,b in zip(result,result[1:])):raise ValueError("Unordered samples")
    return result

def lease_health_window(samples,*,now,seconds):
    if type(now) is not int or now<0 or type(seconds) is not int or not 1<=seconds<=86400:raise ValueError("Invalid window")
    rows=lease_health_history(samples)
    if any(r["stamp"]>now for r in rows):raise ValueError("Future observation")
    return tuple(r for r in rows if r["stamp"]>=now-seconds)

def lease_health_failure_streak(samples):
    streak=0
    for row in reversed(lease_health_history(samples)):
        if row["healthy"]:break
        streak+=1
    return streak

def lease_health_recovery_streak(samples):
    streak=0
    for row in reversed(lease_health_history(samples)):
        if not row["healthy"]:break
        streak+=1
    return streak

def lease_health_window_report(samples,*,now,seconds):
    rows=lease_health_window(samples,now=now,seconds=seconds)
    return {"samples":len(rows),"unhealthy":sum(not r["healthy"] for r in rows),"peak":max((unhealthy_leases(r) for r in rows),default=0),"failure_streak":lease_health_failure_streak(rows),"recovery_streak":lease_health_recovery_streak(rows)}

def lease_health_incident(samples,*,now,seconds,minimum_failures=3):
    if type(minimum_failures) is not int or not 1<=minimum_failures<=1000:raise ValueError("Invalid threshold")
    report=lease_health_window_report(samples,now=now,seconds=seconds)
    return {**report,"alert":report["failure_streak"]>=minimum_failures}

def lease_health_probe_sample(queue,*,maximum=0,clock=time.time):
    stamp=clock()
    if type(stamp) not in (int,float) or not isfinite(stamp) or not 0<=stamp<2**31:raise ValueError("Invalid clock")
    return lease_health_sample(lease_health(queue,max_expired=maximum,clock=lambda:stamp),int(stamp))

def lease_health_append(samples,sample,*,capacity=100):
    if type(capacity) is not int or not 1<=capacity<=1000:raise ValueError("Invalid capacity")
    rows=lease_health_history(samples)
    row=lease_health_sample(sample,sample["stamp"])
    if rows and rows[-1]["stamp"]>=row["stamp"]:raise ValueError("Unordered sample")
    return (*rows,row)[-capacity:]

def lease_health_require_recent(samples,*,now,max_age):
    if type(max_age) is not int or max_age<1:raise ValueError("Invalid age")
    rows=lease_health_window(samples,now=now,seconds=max_age)
    if not rows:raise RuntimeError("Health observation missing")
    return rows[-1]


def lease_quorum_policy(*,minimum_healthy,maximum_unhealthy,required=()):
    if type(minimum_healthy) is not int or minimum_healthy<1 or type(maximum_unhealthy) is not int or maximum_unhealthy<0 or not isinstance(required,(list,tuple)) or len(required)>100 or any(not isinstance(k,str) or not k for k in required):raise ValueError('Invalid quorum policy')
    return {'minimum_healthy':minimum_healthy,'maximum_unhealthy':maximum_unhealthy,'required':tuple(dict.fromkeys(required))}

def lease_quorum_report(results,policy):
    rows=validate_fleet_health(results);p=lease_quorum_policy(**policy);healthy=lease_healthy_queues(rows);count=lease_fleet_unhealthy_count(rows)
    return {'ready':len(healthy)>=p['minimum_healthy'] and count<=p['maximum_unhealthy'] and set(p['required'])<=set(healthy),'healthy':healthy,'unhealthy':unhealthy_queues(rows),'unhealthy_leases':count}

def lease_quorum_require(results,policy):
    r=lease_quorum_report(results,policy)
    if not r['ready']:raise RuntimeError('Lease quorum failed')
    return r

def lease_fleet_snapshot(results):
    rows=validate_fleet_health(results)
    return {k:{n:v[n] for n in ('healthy','expired','missing')} for k,v in rows.items()}

def lease_fleet_digest(results):
    import hashlib,json
    return hashlib.sha256(json.dumps(lease_fleet_snapshot(results),sort_keys=True).encode()).hexdigest()

def lease_fleet_verify(results,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(lease_fleet_digest(results),digest):raise ValueError('Health snapshot mismatch')
    return lease_fleet_snapshot(results)

def lease_fleet_require_improvement(before,after):
    a,b=map(validate_fleet_health,(before,after))
    if a.keys()!=b.keys() or lease_fleet_regressed(a,b) or any(unhealthy_leases(b[k])>unhealthy_leases(a[k]) for k in a):raise RuntimeError('Fleet regressed')
    return lease_fleet_changes(a,b)

def lease_queue_budgets(results,limits):
    rows=validate_fleet_health(results)
    if not isinstance(limits,dict) or rows.keys()!=limits.keys() or any(type(v) is not int or v<0 for v in limits.values()):raise ValueError('Invalid budgets')
    return {k:lease_budget_exceeded(v,limits[k]) for k,v in rows.items()}

def lease_queue_require_budgets(results,limits):
    r=lease_queue_budgets(results,limits)
    if any(r.values()):raise RuntimeError('Queue budget exceeded')
    return r

def lease_quorum_probe(queues,policy,*,clock=time.time):
    p=lease_quorum_policy(**policy)
    return lease_quorum_report(probe_queues(queues,maximum=0,clock=clock),p)


def probe_queue_fleet(queues,*,limits,actor,authorize,clock=time.time):
    """Use one clock snapshot for all queue probes and preflight authorization.

    Each database is queried independently; this is not a distributed
    transactional snapshot.
    """
    from .orm_tools import sync_call
    if (not isinstance(queues,dict) or not 1<=len(queues)<=100
            or any(not isinstance(k,str) or not 1<=len(k)<=200 for k in queues)
            or not isinstance(limits,dict) or limits.keys()!=queues.keys()
            or any(type(v) is not int or v<0 for v in limits.values())
            or not callable(clock)):
        raise ValueError("Invalid fleet policy")
    registry=dict(queues)
    limits=dict(limits)
    if actor is None or not callable(authorize):
        raise PermissionError("Fleet probe denied")
    for name in registry:
        if sync_call(authorize,actor,name) is not True:
            raise PermissionError("Fleet probe denied")
    stamp=clock()
    if type(stamp) not in (int,float) or not isfinite(stamp) or not 0<=stamp<2**31:
        raise ValueError("Invalid health clock")
    results={}
    errors={}
    for name,queue in registry.items():
        try:
            results[name]=lease_report(queue,maximum=limits[name],clock=lambda:stamp)
        except Exception as exc:
            errors[name]=type(exc).__name__
    unhealthy=tuple(name for name in registry if name in errors or not results[name]["healthy"])
    return {"stamp":int(stamp),"healthy":not unhealthy,"queues":results,
            "errors":errors,"unhealthy_queues":unhealthy,
            "expired":sum(row["expired"] for row in results.values()),
            "missing":sum(row["missing"] for row in results.values())}
