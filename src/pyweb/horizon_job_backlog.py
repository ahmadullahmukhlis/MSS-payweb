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
