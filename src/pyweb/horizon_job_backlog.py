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
    if type(minimum_age) is not int or minimum_age<0:raise ValueError('Invalid age')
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
