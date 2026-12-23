"""Aggregate job-name backlog and oldest due work without reading job payloads."""
import time
from sqlalchemy import select,func,case
from .queue import Job,Queue

def job_backlog(queue, actor, names, authorize, *, now=None):
    if not isinstance(queue,Queue) or not callable(authorize):
        raise TypeError("Queue and authorization policy required")
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100:
        raise ValueError("Expected 1 to 100 registered job names")
    if any(not isinstance(n,str) or n not in queue.handlers for n in names) or len(set(names))!=len(names):
        raise ValueError("Unknown or duplicate job name")
    if actor is None or any(authorize(actor,n) is not True for n in names):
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

def backlog_due_ratio(rows):
    total=backlog_totals(rows)
    return total["due"]/total["pending"] if total["pending"] else None

def backlog_oldest(rows):
    return max((r["oldest_due_seconds"] for r in backlog_validate(rows) if r["oldest_due_seconds"] is not None),default=None)

def backlog_overdue_handlers(rows,*,minimum_age):
    if type(minimum_age) is not int or minimum_age<0: raise ValueError("Invalid age")
    return tuple(r["name"] for r in backlog_validate(rows) if r["oldest_due_seconds"] is not None and r["oldest_due_seconds"]>=minimum_age)

def backlog_capacity(rows,capacities):
    rows=backlog_validate(rows)
    if not isinstance(capacities,dict) or capacities.keys()!={r["name"] for r in rows} or any(type(v) is not int or v<0 for v in capacities.values()): raise ValueError("Invalid capacities")
    return {r["name"]:{"due":r["due"],"capacity":capacities[r["name"]],"excess":max(0,r["due"]-capacities[r["name"]])} for r in rows}

def backlog_changes(before,after):
    a,b=({r["name"]:r for r in backlog_validate(rows)} for rows in (before,after))
    if a.keys()!=b.keys(): raise ValueError("Scope mismatch")
    return {n:{k:b[n][k]-a[n][k] for k in ("pending","waiting","running","failed","due")} for n in a}

def backlog_rank(rows,*,field='due'):
    if field not in ("pending","waiting","running","failed","due"): raise ValueError("Invalid ranking field")
    return tuple(r["name"] for r in sorted(backlog_validate(rows),key=lambda r:(-r[field],r["name"])))

def backlog_readiness(rows,*,max_due,max_failed,max_age):
    if any(type(v) is not int or v<0 for v in (max_due,max_failed,max_age)): raise ValueError("Invalid limits")
    rows=backlog_validate(rows);total=backlog_totals(rows);age=backlog_oldest(rows)
    return {"ready":total["due"]<=max_due and total["failed"]<=max_failed and (age is None or age<=max_age),"totals":total,"oldest":age}

def require_backlog_ready(rows,**limits):
    report=backlog_readiness(rows,**limits)
    if not report["ready"]: raise RuntimeError("Queue backlog exceeds policy")
    return report
