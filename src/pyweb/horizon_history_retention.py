"""Bounded cleanup of historical attempt telemetry, independent of queued work."""
import time
from sqlalchemy import select,delete
from .queue_history import QueueAttempt

def prune_attempts(db,*,days=30,limit=1000,now=None):
    if type(days) is not int or not 1<=days<=365 or type(limit) is not int or not 1<=limit<=10000:
        raise ValueError("Invalid retention options")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:raise ValueError("Invalid time")
    cutoff=stamp//60-days*1440
    with db.transaction() as s:
        ids=list(s.scalars(select(QueueAttempt.id).where(QueueAttempt.minute<cutoff).order_by(QueueAttempt.id).limit(limit+1)))
        if not ids:return {"removed":0,"more":False}
        removed=s.execute(delete(QueueAttempt).where(QueueAttempt.id.in_(ids[:limit]),QueueAttempt.minute<cutoff)).rowcount
        return {"removed":removed,"more":len(ids)>limit}

def retention_cutoff(days,now):
    if type(days) is not int or not 1<=days<=365 or type(now) is not int or not 0<=now<2**63:raise ValueError('Invalid retention cutoff')
    return now//60-days*1440

def retention_scope(workers,outcomes):
    import re
    if not isinstance(workers,(tuple,list)) or not 1<=len(workers)<=100 or any(not isinstance(w,str) or not re.fullmatch(r'[a-f0-9]{32}',w) for w in workers) or len(set(workers))!=len(workers):raise ValueError('Invalid workers')
    if not isinstance(outcomes,(tuple,list)) or not 1<=len(outcomes)<=3 or any(v not in ('done','failed','retried') for v in outcomes) or len(set(outcomes))!=len(outcomes):raise ValueError('Invalid outcomes')
    return tuple(workers),tuple(outcomes)

def retention_preview(db,actor,authorize,*,workers,outcomes=('done','failed','retried'),days=30,limit=1000,now=None):
    from .orm_tools import sync_call
    workers,outcomes=retention_scope(workers,outcomes);cutoff=retention_cutoff(days,int(time.time()) if now is None else now)
    if type(limit) is not int or not 1<=limit<=10000:raise ValueError('Invalid limit')
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,w) is not True for w in workers):raise PermissionError('Retention denied')
    with db.transaction() as s:
        rows=s.execute(select(QueueAttempt.id,QueueAttempt.minute,QueueAttempt.worker,QueueAttempt.outcome).where(QueueAttempt.worker.in_(workers),QueueAttempt.outcome.in_(outcomes),QueueAttempt.minute<cutoff).order_by(QueueAttempt.id).limit(limit+1)).all()
    return {'cutoff':cutoff,'items':tuple({'id':i,'minute':t,'worker':w,'outcome':o} for i,t,w,o in rows[:limit]),'more':len(rows)>limit}

def validate_retention_plan(plan):
    import re
    if not isinstance(plan,dict) or set(plan)!={'cutoff','items','more'} or type(plan['cutoff']) is not int or not -(365*1440)<=plan['cutoff']<2**63 or type(plan['more']) is not bool or not isinstance(plan['items'],(list,tuple)) or len(plan['items'])>10000:raise ValueError('Invalid retention plan')
    seen=set()
    for r in plan['items']:
        if not isinstance(r,dict) or set(r)!={'id','minute','worker','outcome'} or type(r['id']) is not int or not 1<=r['id']<2**63 or r['id'] in seen or type(r['minute']) is not int or not 0<=r['minute']<plan['cutoff']:raise ValueError('Invalid attempt')
        retention_scope([r['worker']],[r['outcome']]);seen.add(r['id'])
    return {'cutoff':plan['cutoff'],'items':tuple(sorted((dict(r) for r in plan['items']),key=lambda r:r['id'])),'more':plan['more']}

def retention_digest(plan):
    import hashlib,json
    return hashlib.sha256(json.dumps(validate_retention_plan(plan),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def retention_plan_report(plan):
    from collections import Counter
    p=validate_retention_plan(plan)
    return {'eligible':len(p['items']),'by_outcome':dict(Counter(r['outcome'] for r in p['items'])),'more':p['more'],'digest':retention_digest(p)}

def retention_exclude(plan,identities):
    p=validate_retention_plan(plan)
    if not isinstance(identities,(list,tuple)) or len(identities)>10000 or any(type(i) is not int or not 1<=i<2**63 for i in identities) or len(set(identities))!=len(identities):raise ValueError('Invalid exclusions')
    excluded=set(identities)
    return {**p,'items':tuple(r for r in p['items'] if r['id'] not in excluded)}

def retention_apply(db,actor,authorize,plan,*,expected):
    import hmac
    from .orm_tools import sync_call
    p=validate_retention_plan(plan)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(retention_digest(p),expected):raise ValueError('Retention plan changed')
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,w) is not True for w in {r['worker'] for r in p['items']}):raise PermissionError('Retention denied')
    if p['cutoff']>int(time.time())//60-1440:raise ValueError('Retention cutoff too recent')
    with db.transaction() as s:
        from sqlalchemy import tuple_
        items=p['items']
        # Four bind parameters per candidate; remain below common SQLite
        # parameter ceilings even when the confirmation contains 10,000 rows.
        for offset in range(0,len(items),200):
            keys=[(r['id'],r['minute'],r['worker'],r['outcome']) for r in items[offset:offset+200]]
            changed=s.execute(delete(QueueAttempt).where(
                tuple_(QueueAttempt.id,QueueAttempt.minute,QueueAttempt.worker,QueueAttempt.outcome).in_(keys)
            ).execution_options(synchronize_session=False)).rowcount
            if changed!=len(keys):raise RuntimeError('Retention selection changed')
    return {'removed':len(p['items']),'more':p['more']}

def prune_authorized_attempts(db,actor,authorize,**options):
    plan=retention_preview(db,actor,authorize,**options)
    return retention_apply(db,actor,authorize,plan,expected=retention_digest(plan))

def retention_require_complete(result):
    if not isinstance(result,dict) or type(result.get('more')) is not bool or type(result.get('removed')) is not int or result['removed']<0:raise ValueError('Invalid retention result')
    if result['more']:raise RuntimeError('Further telemetry remains')
    return result


from sqlalchemy import func
import re

def retention_filter_criteria(*,days,now,workers=None,outcomes=None):
    criteria=[QueueAttempt.minute<retention_cutoff(days,now)]
    if workers is not None:
        if not isinstance(workers,(list,tuple)) or not 1<=len(workers)<=100 or any(not isinstance(v,str) or not re.fullmatch(r"[a-f0-9]{32}",v) for v in workers) or len(set(workers))!=len(workers): raise ValueError("Invalid worker selection")
        criteria.append(QueueAttempt.worker.in_(workers))
    if outcomes is not None:
        if not isinstance(outcomes,(list,tuple)) or not 1<=len(outcomes)<=3 or any(v not in ("done","failed","retried") for v in outcomes) or len(set(outcomes))!=len(outcomes): raise ValueError("Invalid outcomes")
        criteria.append(QueueAttempt.outcome.in_(outcomes))
    return tuple(criteria)

def retention_count(db,**scope):
    with db.transaction() as s: return s.scalar(select(func.count()).select_from(QueueAttempt).where(*retention_filter_criteria(**scope)))

def retention_outcomes(db,**scope):
    with db.transaction() as s: rows=dict(s.execute(select(QueueAttempt.outcome,func.count()).where(*retention_filter_criteria(**scope)).group_by(QueueAttempt.outcome)).all())
    return {v:rows.get(v,0) for v in ("done","failed","retried")}

def retention_preview_scoped(db,*,limit=1000,**scope):
    if type(limit) is not int or not 1<=limit<=10000: raise ValueError("Invalid limit")
    criteria=retention_filter_criteria(**scope)
    with db.transaction() as s:
        rows=s.execute(select(QueueAttempt.id,QueueAttempt.worker,QueueAttempt.outcome,QueueAttempt.minute).where(*criteria).order_by(QueueAttempt.id).limit(limit+1)).all()
    return {"rows":tuple({"id":i,"worker":w,"outcome":o,"minute":m} for i,w,o,m in rows[:limit]),"more":len(rows)>limit}

def retention_prune_scoped(db,*,limit=1000,**scope):
    if type(limit) is not int or not 1<=limit<=10000: raise ValueError("Invalid limit")
    criteria=retention_filter_criteria(**scope)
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
    with db.transaction() as s: return s.scalar(select(func.min(QueueAttempt.minute)).where(*retention_filter_criteria(**scope)))

def retention_runtime_total(db,**scope):
    with db.transaction() as s: return int(s.scalar(select(func.coalesce(func.sum(QueueAttempt.runtime_ms),0)).where(*retention_filter_criteria(**scope))))

def retention_authorized_prune(db,actor,workers,authorize,*,days,now,limit=1000,outcomes=None):
    from .orm_tools import sync_call
    if workers is None: raise ValueError("Explicit worker selection required")
    retention_filter_criteria(days=days,now=now,workers=workers,outcomes=outcomes)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,w) is not True for w in workers): raise PermissionError("Retention denied")
    return retention_prune_scoped(db,days=days,now=now,workers=workers,outcomes=outcomes,limit=limit)


def retention_authorized_batches(db,actor,workers,authorize,*,days,now,limit=1000,max_batches=10,outcomes=None):
    """Recheck authorization on each bounded telemetry cleanup batch."""
    if type(max_batches) is not int or not 1<=max_batches<=100:
        raise ValueError("Invalid batch budget")
    if not isinstance(workers,(tuple,list)) or not workers:
        raise ValueError("Explicit worker selection required")
    workers=tuple(workers)
    if outcomes is not None:
        if not isinstance(outcomes,(list,tuple)):raise ValueError("Invalid outcomes")
        outcomes=tuple(outcomes)
    removed=0
    batches=0
    for _ in range(max_batches):
        report=retention_authorized_prune(db,actor,workers,authorize,days=days,now=now,limit=limit,outcomes=outcomes)
        removed+=report["removed"]
        batches+=1
        if not report["more"] or not report["removed"]:break
    return {"removed":removed,"more":report["more"],"batches":batches}
