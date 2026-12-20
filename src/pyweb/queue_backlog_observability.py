import time
from sqlalchemy import select,func,case
from .queue import Job

def snapshot(queue,*,clock=time.time,name=None,include_ready=False):
    if not callable(clock) or type(include_ready) is not bool or (name is not None and (not isinstance(name,str) or not 1<=len(name)<=200)):
        raise ValueError("Invalid backlog policy")
    stamp=clock()
    if type(stamp) not in (int,float) or not 0<=stamp<2**63:raise ValueError("Invalid clock")
    now=int(stamp)
    filters=[] if name is None else [Job.name==name]
    with queue.db.transaction() as session:
        counts=dict(session.execute(select(Job.state,func.count()).where(*filters).group_by(Job.state)).all())
        oldest=session.scalar(select(func.min(Job.available)).where(*filters,Job.state=="pending",Job.available<=now))
        expired=session.scalar(select(func.count()).select_from(Job).where(*filters,Job.state=="running",Job.lease_until<=now))
        result={"counts":counts,"oldest_ready_age_seconds":None if oldest is None else max(0,now-oldest),"expired_leases":expired}
        if include_ready:
            ready=session.scalar(select(func.count()).select_from(Job).where(*filters,Job.state=="pending",Job.available<=now))
            result.update(ready=ready,delayed=session.scalar(select(func.count()).select_from(Job).where(*filters,Job.state=="pending",Job.available>now)))
    return result

def validate_snapshot(row):
    if not isinstance(row,dict) or not isinstance(row.get("counts"),dict) or any(not isinstance(k,str) or type(v) is not int or v<0 for k,v in row["counts"].items()):raise ValueError("Invalid counts")
    age=row.get("oldest_ready_age_seconds");expired=row.get("expired_leases")
    if (age is not None and (type(age) is not int or age<0)) or type(expired) is not int or expired<0:raise ValueError("Invalid metrics")
    return row

def pending_count(row):
    return validate_snapshot(row)["counts"].get("pending",0)

def total_jobs(row):
    return sum(validate_snapshot(row)["counts"].values())

def validate_thresholds(max_pending,max_age,max_expired):
    if any(type(v) is not int or v<0 for v in (max_pending,max_age,max_expired)):raise ValueError("Invalid thresholds")
    return max_pending,max_age,max_expired

def backlog_violations(row,*,max_pending=1000,max_age=300,max_expired=0):
    validate_thresholds(max_pending,max_age,max_expired);validate_snapshot(row)
    return tuple(k for k,v,limit in (("pending",pending_count(row),max_pending),("age",row["oldest_ready_age_seconds"] or 0,max_age),("expired",row["expired_leases"],max_expired)) if v>limit)

def backlog_report(row,**limits):
    violations=backlog_violations(row,**limits)
    return {"pending":pending_count(row),"total":total_jobs(row),"violations":violations,"healthy":not violations}

def require_healthy_backlog(row,**limits):
    report=backlog_report(row,**limits)
    if not report["healthy"]:raise RuntimeError("Backlog thresholds exceeded")
    return report

def backlog_changes(previous,current):
    a,b=(validate_snapshot(r)["counts"] for r in (previous,current))
    return {k:b.get(k,0)-a.get(k,0) for k in sorted(a.keys()|b.keys())}

def queue_report(queue,*,clock=time.time,**limits):
    return backlog_report(snapshot(queue,clock=clock),**limits)

def fleet_report(queues,**limits):
    if not isinstance(queues,dict) or not 1<=len(queues)<=100 or any(not isinstance(n,str) or not n for n in queues):raise ValueError("Invalid queues")
    rows={n:queue_report(q,**limits) for n,q in queues.items()}
    return {"queues":rows,"unhealthy":tuple(n for n,r in rows.items() if not r["healthy"])}
