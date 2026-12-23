"""Bounded cleanup of historical attempt telemetry, independent of queued work."""
import time
from sqlalchemy import select,delete
from .queue_history import QueueAttempt

def prune_attempts(db,*,days=30,limit=1000,now=None):
    if type(days) is not int or not 1<=days<=365 or type(limit) is not int or not 1<=limit<=10000:
        raise ValueError("Invalid retention options")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid time")
    cutoff=stamp//60-days*1440
    with db.transaction() as s:
        ids=list(s.scalars(select(QueueAttempt.id).where(QueueAttempt.minute<cutoff).order_by(QueueAttempt.id).limit(limit+1)))
        if not ids:return {"removed":0,"more":False}
        removed=s.execute(delete(QueueAttempt).where(QueueAttempt.id.in_(ids[:limit]),QueueAttempt.minute<cutoff)).rowcount
        return {"removed":removed,"more":len(ids)>limit}

from sqlalchemy import func
import re

def retention_cutoff(days,now):
    if type(days) is not int or not 1<=days<=365 or type(now) is not int or not 0<=now<2**63: raise ValueError("Invalid retention options")
    return now//60-days*1440

def retention_scope(*,days,now,workers=None,outcomes=None):
    criteria=[QueueAttempt.minute<retention_cutoff(days,now)]
    if workers is not None:
        if not isinstance(workers,(list,tuple)) or not 1<=len(workers)<=100 or any(not isinstance(v,str) or not re.fullmatch(r"[a-f0-9]{32}",v) for v in workers) or len(set(workers))!=len(workers): raise ValueError("Invalid worker selection")
        criteria.append(QueueAttempt.worker.in_(workers))
    if outcomes is not None:
        if not isinstance(outcomes,(list,tuple)) or not 1<=len(outcomes)<=3 or any(v not in ("done","failed","retried") for v in outcomes) or len(set(outcomes))!=len(outcomes): raise ValueError("Invalid outcomes")
        criteria.append(QueueAttempt.outcome.in_(outcomes))
    return tuple(criteria)

def retention_count(db,**scope):
    with db.transaction() as s: return s.scalar(select(func.count()).select_from(QueueAttempt).where(*retention_scope(**scope)))

def retention_outcomes(db,**scope):
    with db.transaction() as s: rows=dict(s.execute(select(QueueAttempt.outcome,func.count()).where(*retention_scope(**scope)).group_by(QueueAttempt.outcome)).all())
    return {v:rows.get(v,0) for v in ("done","failed","retried")}

def retention_preview(db,*,limit=1000,**scope):
    if type(limit) is not int or not 1<=limit<=10000: raise ValueError("Invalid limit")
    criteria=retention_scope(**scope)
    with db.transaction() as s:
        rows=s.execute(select(QueueAttempt.id,QueueAttempt.worker,QueueAttempt.outcome,QueueAttempt.minute).where(*criteria).order_by(QueueAttempt.id).limit(limit+1)).all()
    return {"rows":tuple({"id":i,"worker":w,"outcome":o,"minute":m} for i,w,o,m in rows[:limit]),"more":len(rows)>limit}

def retention_prune_scoped(db,*,limit=1000,**scope):
    if type(limit) is not int or not 1<=limit<=10000: raise ValueError("Invalid limit")
    criteria=retention_scope(**scope)
    with db.transaction() as s:
        ids=list(s.scalars(select(QueueAttempt.id).where(*criteria).order_by(QueueAttempt.id).limit(limit+1)))
        removed=s.execute(delete(QueueAttempt).where(QueueAttempt.id.in_(ids[:limit]),*criteria)).rowcount if ids else 0
    return {"removed":removed,"more":len(ids)>limit}

def retention_prune_batches(db,*,max_batches=10,limit=1000,**scope):
    if type(max_batches) is not int or not 1<=max_batches<=100: raise ValueError("Invalid batch budget")
    removed=0;more=True;batches=0
    for _ in range(max_batches):
        row=retention_prune_scoped(db,limit=limit,**scope)
        removed+=row["removed"];more=row["more"];batches+=1
        if not more: break
    return {"removed":removed,"more":more,"batches":batches}

def retention_oldest_minute(db,**scope):
    with db.transaction() as s: return s.scalar(select(func.min(QueueAttempt.minute)).where(*retention_scope(**scope)))

def retention_runtime_total(db,**scope):
    with db.transaction() as s: return int(s.scalar(select(func.coalesce(func.sum(QueueAttempt.runtime_ms),0)).where(*retention_scope(**scope))))

def retention_authorized_prune(db,actor,workers,authorize,*,days,now,limit=1000,outcomes=None):
    from .orm_tools import sync_call
    if workers is None: raise ValueError("Explicit worker selection required")
    retention_scope(days=days,now=now,workers=workers,outcomes=outcomes)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,w) is not True for w in workers): raise PermissionError("Retention denied")
    return retention_prune_scoped(db,days=days,now=now,workers=workers,outcomes=outcomes,limit=limit)
