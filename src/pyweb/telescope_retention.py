"""Bounded retention maintenance for persistent diagnostic metadata."""
import time
from sqlalchemy import select, delete
from .request_diagnostics import RequestEntry
from .watchers import WatcherEntry

def prune_batch(db, *, days=7, limit=500, now=None):
    if type(days) is not int or not 1<=days<=365 or type(limit) is not int or not 1<=limit<=1000:
        raise ValueError("Invalid retention batch")
    end=int(time.time()) if now is None else now
    if type(end) is not int or end<0:
        raise ValueError("Invalid time")
    cutoff=end-days*86400
    counts={}
    more=False
    with db.transaction() as s:
        for name,model in (("requests",RequestEntry),("watchers",WatcherEntry)):
            ids=list(s.scalars(select(model.id).where(model.recorded<cutoff).order_by(model.id).limit(limit+1)))
            more=more or len(ids)>limit
            counts[name]=s.execute(delete(model).where(model.id.in_(ids[:limit]),model.recorded<cutoff)).rowcount if ids else 0
    return {"deleted":counts,"more":more,"cutoff":cutoff}

def retention_cutoff(days,now):
    if type(days) is not int or not 1<=days<=365 or type(now) is not int or now<0:raise ValueError('Invalid retention policy')
    return now-days*86400

def retention_models():
    return {'requests':RequestEntry,'watchers':WatcherEntry}

def retention_policy(days,*,limit=500):
    if not isinstance(days,dict) or not days or not set(days)<=set(retention_models()) or type(limit) is not int or not 1<=limit<=1000:raise ValueError('Invalid retention policy')
    for value in days.values():retention_cutoff(value,0)
    return dict(days)

def retention_plan(days,*,now=None,limit=500):
    policy=retention_policy(days,limit=limit); now=int(time.time()) if now is None else now
    return {name:{'cutoff':retention_cutoff(d,now),'limit':limit} for name,d in policy.items()}

def retention_candidates(session,model,cutoff,limit):
    return list(session.scalars(select(model.id).where(model.recorded<cutoff).order_by(model.id).limit(limit+1)))

def retention_preview(db,days,*,now=None,limit=500):
    plan=retention_plan(days,now=now,limit=limit);result={}
    with db.transaction() as s:
        for name,p in plan.items():
            ids=retention_candidates(s,retention_models()[name],p['cutoff'],limit)
            result[name]={'eligible':min(limit,len(ids)),'more':len(ids)>limit,'cutoff':p['cutoff']}
    return result

def retention_apply(db,days,*,now=None,limit=500):
    plan=retention_plan(days,now=now,limit=limit);result={}
    with db.transaction() as s:
        for name,p in plan.items():
            model=retention_models()[name];ids=retention_candidates(s,model,p['cutoff'],limit)
            count=s.execute(delete(model).where(model.id.in_(ids[:limit]),model.recorded<p['cutoff'])).rowcount if ids else 0
            result[name]={'deleted':count,'more':len(ids)>limit,'cutoff':p['cutoff']}
    return result

def retention_run(db,days,*,now=None,limit=500,max_batches=10):
    if type(max_batches) is not int or not 1<=max_batches<=100:raise ValueError('Invalid batch budget')
    now=int(time.time()) if now is None else now
    pending=retention_policy(days,limit=limit);totals=dict.fromkeys(pending,0);batches=0
    while pending and batches<max_batches:
        result=retention_apply(db,pending,now=now,limit=limit);batches+=1
        for name,row in result.items():
            totals[name]+=row['deleted']
            if not row['more']:pending.pop(name)
    return {'deleted':totals,'batches':batches,'more':bool(pending)}

def retention_total(report):
    return sum(report['deleted'].values())

def retention_require_complete(report):
    if report['more']:raise RuntimeError('Retention batch budget exhausted')
    return report
