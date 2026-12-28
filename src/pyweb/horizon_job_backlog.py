"""Aggregate job-name backlog and oldest due work without reading job payloads."""
import time
from sqlalchemy import select,func,case
from .queue import Job,Queue
from .orm_tools import sync_call

def job_backlog(queue, actor, names, authorize, *, now=None):
    if not isinstance(queue,Queue) or not callable(authorize):
        raise TypeError("Queue and authorization policy required")
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100:
        raise ValueError("Expected 1 to 100 registered job names")
    if any(not isinstance(n,str) or n not in queue.handlers for n in names) or len(set(names))!=len(names):
        raise ValueError("Unknown or duplicate job name")
    if actor is None or any(sync_call(authorize,actor,n) is not True for n in names):
        raise PermissionError("Backlog access denied")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:raise ValueError("Invalid time")
    due=(Job.state=="pending") & (Job.available<=stamp)
    with queue.db.transaction() as s:
        rows=s.execute(select(Job.name,Job.state,func.count(),
            func.sum(case((due,1),else_=0)),func.min(case((due,Job.available),else_=None)))
            .where(Job.name.in_(names),Job.state.in_(("pending","waiting","running","failed")))
            .group_by(Job.name,Job.state)).all()
    result={name:{"name":name,"pending":0,"waiting":0,"running":0,"failed":0,
                  "due":0,"oldest_due_seconds":None} for name in names}
    for name,state,count,ready,oldest in rows:
        row=result[name];row[state]=count;row["due"]+=int(ready or 0)
        if oldest is not None:row["oldest_due_seconds"]=max(0,stamp-oldest)
    return [result[name] for name in names]

def backlog_summary(queue,actor,names,authorize,*,now=None,min_due_age=0):
    if type(min_due_age) is not int or not 0<=min_due_age<2**63:
        raise ValueError("Invalid age threshold")
    rows=job_backlog(queue,actor,names,authorize,now=now)
    ages=[r["oldest_due_seconds"] for r in rows if r["oldest_due_seconds"] is not None]
    delayed=[r["name"] for r in rows if r["oldest_due_seconds"] is not None and r["oldest_due_seconds"]>=min_due_age]
    return {"jobs":rows,"totals":{k:sum(r[k] for r in rows) for k in ("pending","waiting","running","failed","due")},
            "oldest_due_seconds":max(ages,default=None),"delayed_handlers":delayed}

def validate_backlog_rows(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>100:raise ValueError('Invalid backlog rows')
    names=set()
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get('name'),str) or not row['name'] or row['name'] in names or any(type(row.get(k)) is not int or row[k]<0 for k in ('pending','waiting','running','failed','due')):raise ValueError('Invalid backlog row')
        age=row.get('oldest_due_seconds')
        if row['due']>row['pending'] or (row['due']==0)!=(age is None) or age is not None and (type(age) is not int or age<0):raise ValueError('Invalid due work')
        names.add(row['name'])
    return tuple(dict(row) for row in rows)

def backlog_delayed(rows,*,minimum_age=60):
    if type(minimum_age) is not int or not 0<=minimum_age<2**63:raise ValueError('Invalid age')
    return tuple(r['name'] for r in validate_backlog_rows(rows) if r['oldest_due_seconds'] is not None and r['oldest_due_seconds']>=minimum_age)

def backlog_due_order(rows):
    return tuple(sorted((r for r in validate_backlog_rows(rows) if r['due']),key=lambda r:(-r['oldest_due_seconds'],-r['due'],r['name'])))

def backlog_state_totals(rows):
    rows=validate_backlog_rows(rows)
    return {k:sum(r[k] for r in rows) for k in ('pending','waiting','running','failed','due')}

def backlog_due_ratio(rows):
    totals=backlog_state_totals(rows)
    return totals['due']/totals['pending'] if totals['pending'] else 0.0

def backlog_limits(rows,*,max_due,max_age,max_failed):
    if any(type(v) is not int or v<0 for v in (max_due,max_age,max_failed)):raise ValueError('Invalid limits')
    return {r['name']:tuple(key for key,failed in [('due',r['due']>max_due),('age',r['oldest_due_seconds'] is not None and r['oldest_due_seconds']>max_age),('failed',r['failed']>max_failed)] if failed) for r in validate_backlog_rows(rows)}

def backlog_require_limits(rows,**limits):
    report=backlog_limits(rows,**limits)
    if any(report.values()):raise RuntimeError('Backlog service-level gate failed')
    return report

def backlog_delta(before,after):
    a={r['name']:r for r in validate_backlog_rows(before)};b={r['name']:r for r in validate_backlog_rows(after)}
    if a.keys()!=b.keys():raise ValueError('Handler inventory changed')
    return {name:{k:b[name][k]-a[name][k] for k in ('pending','waiting','running','failed','due')} for name in a}

def backlog_top_failed(rows,*,limit=10):
    if type(limit) is not int or not 1<=limit<=100:raise ValueError('Invalid limit')
    return tuple(sorted((r for r in validate_backlog_rows(rows) if r['failed']),key=lambda r:(-r['failed'],r['name']))[:limit])

def inspect_backlog_limits(queue,actor,names,authorize,*,now=None,**limits):
    return backlog_limits(job_backlog(queue,actor,names,authorize,now=now),**limits)

def backlog_validate(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>100: raise ValueError("Invalid backlog")
    names=set();result=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"name","pending","waiting","running","failed","due","oldest_due_seconds"} or not isinstance(row["name"],str) or not row["name"] or row["name"] in names or any(type(row[k]) is not int or row[k]<0 for k in ("pending","waiting","running","failed","due")) or row["due"]>row["pending"]: raise ValueError("Invalid backlog row")
        age=row["oldest_due_seconds"]
        if (age is None)!=(row["due"]==0) or age is not None and (type(age) is not int or age<0): raise ValueError("Invalid age")
        names.add(row["name"]);result.append(dict(row))
    return tuple(result)

def backlog_totals(rows):
    rows=backlog_validate(rows)
    return {k:sum(r[k] for r in rows) for k in ("pending","waiting","running","failed","due")}

def backlog_oldest(rows):
    return max((r["oldest_due_seconds"] for r in backlog_validate(rows) if r["oldest_due_seconds"] is not None),default=None)

def backlog_overdue_handlers(rows,*,minimum_age):
    if type(minimum_age) is not int or not 0<=minimum_age<2**63: raise ValueError("Invalid age")
    return tuple(r["name"] for r in backlog_validate(rows) if r["oldest_due_seconds"] is not None and r["oldest_due_seconds"]>=minimum_age)

def backlog_capacity(rows,capacities):
    rows=backlog_validate(rows)
    if not isinstance(capacities,dict) or capacities.keys()!={r["name"] for r in rows} or any(type(v) is not int or not 0<=v<2**63 for v in capacities.values()): raise ValueError("Invalid capacities")
    return {r["name"]:{"due":r["due"],"capacity":capacities[r["name"]],"excess":max(0,r["due"]-capacities[r["name"]])} for r in rows}

def backlog_changes(before,after):
    a,b=({r["name"]:r for r in backlog_validate(rows)} for rows in (before,after))
    if a.keys()!=b.keys(): raise ValueError("Scope mismatch")
    return {n:{k:b[n][k]-a[n][k] for k in ("pending","waiting","running","failed","due")} for n in a}

def backlog_rank(rows,*,field='due'):
    if not isinstance(field,str) or field not in ("pending","waiting","running","failed","due"): raise ValueError("Invalid ranking field")
    return tuple(r["name"] for r in sorted(backlog_validate(rows),key=lambda r:(-r[field],r["name"])))

def backlog_readiness(rows,*,max_due,max_failed,max_age):
    if any(type(v) is not int or v<0 for v in (max_due,max_failed,max_age)): raise ValueError("Invalid limits")
    rows=backlog_validate(rows);total=backlog_totals(rows);age=backlog_oldest(rows)
    return {"ready":total["due"]<=max_due and total["failed"]<=max_failed and (age is None or age<=max_age),"totals":total,"oldest":age}

def require_backlog_ready(rows,**limits):
    report=backlog_readiness(rows,**limits)
    if not report["ready"]: raise RuntimeError("Queue backlog exceeds policy")
    return report


def job_admission_metrics(queue,actor,names,authorize,*,now=None):
    """One query for ready/scheduled pending work and running lease health.

    Wait ages measure current availability, not historical execution latency.
    No job payloads, lease tokens or job errors are returned.
    """
    if not isinstance(queue,Queue) or not callable(authorize):
        raise TypeError("Queue and policy required")
    if (not isinstance(names,(tuple,list)) or not 1<=len(names)<=100
            or any(not isinstance(n,str) or n not in queue.handlers for n in names)
            or len(set(names))!=len(names)):
        raise ValueError("Invalid handler selection")
    names=tuple(names)
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:
        raise ValueError("Invalid report time")
    if actor is None or any(sync_call(authorize,actor,name) is not True for name in names):
        raise PermissionError("Backlog access denied")
    due=(Job.state=="pending") & (Job.available<=stamp)
    scheduled=(Job.state=="pending") & (Job.available>stamp)
    running=Job.state=="running"
    expired=running & (Job.lease_until<=stamp)
    missing=running & Job.lease_until.is_(None)
    live=running & (Job.lease_until>stamp)
    conditions=(due,scheduled,live,expired,missing)
    labels=("due","scheduled","running_live","running_expired","running_missing")
    report={name:{"name":name,**dict.fromkeys(labels,0),
                  "oldest_due_seconds":None,"next_due_in_seconds":None} for name in names}
    stmt=select(Job.name,*(func.sum(case((condition,1),else_=0)) for condition in conditions),
                func.min(case((due,Job.available),else_=None)),
                func.min(case((scheduled,Job.available),else_=None))).where(
                    Job.name.in_(names),Job.state.in_(("pending","running"))
                ).group_by(Job.name)
    with queue.db.transaction() as session:
        for name,*values in session.execute(stmt):
            row=report[name]
            row.update(zip(labels,map(int,values[:5])))
            oldest,upcoming=values[5:]
            row["oldest_due_seconds"]=None if oldest is None else stamp-oldest
            row["next_due_in_seconds"]=None if upcoming is None else upcoming-stamp
    rows=list(report.values())
    return {"as_of":stamp,"jobs":rows,"totals":{key:sum(row[key] for row in rows) for key in labels},
            "oldest_due_seconds":max((row["oldest_due_seconds"] for row in rows if row["oldest_due_seconds"] is not None),default=None),
            "next_due_in_seconds":min((row["next_due_in_seconds"] for row in rows if row["next_due_in_seconds"] is not None),default=None)}


def backlog_drain_estimates(rows,throughput):
    """Estimate seconds to drain due work, assuming no new arrivals."""
    from math import isfinite,ceil
    from fractions import Fraction
    rows=backlog_validate(rows)
    if not isinstance(throughput,dict) or throughput.keys()!={r["name"] for r in rows} or any(type(v) not in (int,float) or not isfinite(v) or not 0<=v<=1000000 for v in throughput.values()):
        raise ValueError("Invalid throughput")
    result={}
    for row in rows:
        name=row["name"]
        due=row["due"]
        rate=throughput[name]
        seconds=0 if not due else ceil(Fraction(due)/Fraction(rate)) if rate else None
        result[name]={"due":due,"jobs_per_second":rate,"estimated_seconds":seconds}
    return {"handlers":result,"blocked":tuple(k for k,v in result.items() if v["estimated_seconds"] is None),
            "estimated_parallel_seconds":None if any(v["estimated_seconds"] is None for v in result.values()) else max((v["estimated_seconds"] for v in result.values()),default=0)}
