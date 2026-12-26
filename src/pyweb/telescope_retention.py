"""Bounded retention maintenance for persistent diagnostic metadata."""
import time
from sqlalchemy import select, delete
from .request_diagnostics import RequestEntry
from .watchers import WatcherEntry

def prune_batch(db, *, days=7, limit=500, now=None):
    if type(days) is not int or not 1<=days<=365 or type(limit) is not int or not 1<=limit<=1000:
        raise ValueError("Invalid retention batch")
    end=int(time.time()) if now is None else now
    if type(end) is not int or not 0<=end<2**63:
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
    if type(days) is not int or not 1<=days<=365 or type(now) is not int or not 0<=now<2**63:raise ValueError('Invalid retention policy')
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


def _authorized_retention_plan(days,actor,authorize,*,now,limit,action):
    from .orm_tools import sync_call
    plan=retention_plan(days,now=now,limit=limit)
    if actor is None or not callable(authorize) or any(
        sync_call(authorize,actor,name,action,p["cutoff"]) is not True for name,p in plan.items()
    ):
        raise PermissionError("Retention denied")
    return plan

def _retention_selection(session,plan):
    result={}
    for name,p in plan.items():
        model=retention_models()[name]
        rows=session.execute(select(model.id,model.recorded).where(model.recorded<p["cutoff"])
            .order_by(model.recorded,model.id).limit(p["limit"]+1)).all()
        result[name]={"cutoff":p["cutoff"],"rows":[tuple(row) for row in rows[:p["limit"]]],
                      "more":len(rows)>p["limit"]}
    return result

def _retention_digest(selection):
    import hashlib,json
    return hashlib.sha256(json.dumps(selection,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def retention_confirmable_preview(db,days,*,actor,authorize,now,limit=500):
    """Read the exact candidate identities without exposing them to callers."""
    plan=_authorized_retention_plan(days,actor,authorize,now=now,limit=limit,action="preview")
    with db.transaction() as session:
        selection=_retention_selection(session,plan)
    return {"digest":_retention_digest(selection),"tables":{
        name:{"eligible":len(row["rows"]),"more":row["more"],"cutoff":row["cutoff"]}
        for name,row in selection.items()}}

def retention_confirmed_apply(db,days,*,actor,authorize,now,expected,limit=500):
    """Reject changed selections and roll back all tables on a row conflict.

    Confirmation detects changes to the selected IDs and recorded timestamps;
    it is not a signature and does not replace authorization.
    """
    import hmac,re
    from sqlalchemy import tuple_
    if not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected):
        raise ValueError("Invalid confirmation")
    plan=_authorized_retention_plan(days,actor,authorize,now=now,limit=limit,action="delete")
    with db.transaction() as session:
        selection=_retention_selection(session,plan)
        if not hmac.compare_digest(_retention_digest(selection),expected):
            raise ValueError("Retention selection changed")
        result={}
        for name,row in selection.items():
            model=retention_models()[name]
            keys=row["rows"]
            count=session.execute(delete(model).where(tuple_(model.id,model.recorded).in_(keys),
                model.recorded<row["cutoff"])).rowcount if keys else 0
            if count!=len(keys):
                raise RuntimeError("Retention selection changed")
            result[name]={"deleted":count,"more":row["more"],"cutoff":row["cutoff"]}
    return result


def retention_preview_readiness(preview):
    """Summarize a reviewed deletion preview without approving deletion."""
    import re
    if not isinstance(preview,dict) or set(preview)!={"digest","tables"} or not isinstance(preview["digest"],str) or not re.fullmatch(r"[a-f0-9]{64}",preview["digest"]):
        raise ValueError("Invalid preview")
    rows=preview["tables"]
    if not isinstance(rows,dict) or not rows or not rows.keys()<=retention_models().keys():
        raise ValueError("Invalid table selection")
    for row in rows.values():
        if not isinstance(row,dict) or set(row)!={"eligible","more","cutoff"} or type(row["eligible"]) is not int or not 0<=row["eligible"]<=1000 or type(row["more"]) is not bool or type(row["cutoff"]) is not int:
            raise ValueError("Invalid table preview")
    incomplete=tuple(key for key,row in rows.items() if row["more"])
    return {"digest":preview["digest"],"eligible":sum(row["eligible"] for row in rows.values()),
            "incomplete_tables":incomplete,"complete":not incomplete}
