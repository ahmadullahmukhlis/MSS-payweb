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

def retention_cutoff(days,now):
    if type(days) is not int or not 1<=days<=365 or type(now) is not int or now<0:raise ValueError('Invalid retention cutoff')
    return now//60-days*1440

def retention_scope(workers,outcomes):
    import re
    if not isinstance(workers,(tuple,list)) or not 1<=len(workers)<=100 or any(not isinstance(w,str) or not re.fullmatch(r'[a-f0-9]{32}',w) for w in workers) or len(set(workers))!=len(workers):raise ValueError('Invalid workers')
    if not isinstance(outcomes,(tuple,list)) or not outcomes or any(v not in ('done','failed','retried') for v in outcomes) or len(set(outcomes))!=len(outcomes):raise ValueError('Invalid outcomes')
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
    if not isinstance(plan,dict) or set(plan)!={'cutoff','items','more'} or type(plan['cutoff']) is not int or type(plan['more']) is not bool or not isinstance(plan['items'],(list,tuple)) or len(plan['items'])>10000:raise ValueError('Invalid retention plan')
    seen=set()
    for r in plan['items']:
        if not isinstance(r,dict) or set(r)!={'id','minute','worker','outcome'} or type(r['id']) is not int or r['id']<1 or r['id'] in seen or type(r['minute']) is not int or not 0<=r['minute']<plan['cutoff']:raise ValueError('Invalid attempt')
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
    if not isinstance(identities,(list,tuple)) or len(identities)>10000 or any(type(i) is not int or i<1 for i in identities):raise ValueError('Invalid exclusions')
    return {**p,'items':tuple(r for r in p['items'] if r['id'] not in identities)}

def retention_apply(db,actor,authorize,plan,*,expected):
    import hmac
    from .orm_tools import sync_call
    p=validate_retention_plan(plan)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(retention_digest(p),expected):raise ValueError('Retention plan changed')
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,w) is not True for w in {r['worker'] for r in p['items']}):raise PermissionError('Retention denied')
    if p['cutoff']>int(time.time())//60-1440:raise ValueError('Retention cutoff too recent')
    with db.transaction() as s:
        for r in p['items']:
            changed=s.execute(delete(QueueAttempt).where(QueueAttempt.id==r['id'],QueueAttempt.minute==r['minute'],QueueAttempt.worker==r['worker'],QueueAttempt.outcome==r['outcome'])).rowcount
            if changed!=1:raise RuntimeError('Retention selection changed')
    return {'removed':len(p['items']),'more':p['more']}

def prune_authorized_attempts(db,actor,authorize,**options):
    plan=retention_preview(db,actor,authorize,**options)
    return retention_apply(db,actor,authorize,plan,expected=retention_digest(plan))

def retention_require_complete(result):
    if not isinstance(result,dict) or type(result.get('more')) is not bool or type(result.get('removed')) is not int:raise ValueError('Invalid retention result')
    if result['more']:raise RuntimeError('Further telemetry remains')
    return result
