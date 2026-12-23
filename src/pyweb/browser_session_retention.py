"""Bounded cleanup of expired server-side browser sessions."""
import time
from sqlalchemy import select,delete
from .security import BrowserSession

def prune_browser_sessions(db,*,limit=250,now=None,user_id=None):
    if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid cleanup limit")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:raise ValueError("Invalid cutoff")
    if user_id is not None and (type(user_id) is not int or not 1<=user_id<2**63):raise ValueError("Invalid user identity")
    conditions=[BrowserSession.expires<=stamp]
    if user_id is not None:conditions.append(BrowserSession.user_id==user_id)
    with db.transaction() as s:
        keys=list(s.scalars(select(BrowserSession.digest).where(*conditions).order_by(BrowserSession.digest).limit(limit+1)))
        if not keys:return {"removed":0,"more":False}
        removed=s.execute(delete(BrowserSession).where(BrowserSession.digest.in_(keys[:limit]),*conditions)).rowcount
        return {"removed":removed,"more":len(keys)>limit}

def retention_cutoff(now=None):
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:raise ValueError('Invalid cutoff')
    return stamp

def retention_scope(*,now=None,user_id=None):
    stamp=retention_cutoff(now)
    if user_id is not None and (type(user_id) is not int or not 1<=user_id<2**63):raise ValueError('Invalid owner')
    return (BrowserSession.expires<=stamp,) if user_id is None else (BrowserSession.expires<=stamp,BrowserSession.user_id==user_id)

def expired_session_count(db,*,now=None,user_id=None):
    from sqlalchemy import func
    with db.transaction() as s:return s.scalar(select(func.count()).select_from(BrowserSession).where(*retention_scope(now=now,user_id=user_id)))

def expired_owner_page(db,*,now=None,after=0,limit=100):
    from sqlalchemy import func
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:raise ValueError('Invalid page')
    stmt=select(BrowserSession.user_id,func.count()).where(*retention_scope(now=now),BrowserSession.user_id>after).group_by(BrowserSession.user_id).order_by(BrowserSession.user_id).limit(limit+1)
    with db.transaction() as s:rows=s.execute(stmt).all()
    return {'data':[{'user_id':u,'expired':c} for u,c in rows[:limit]],'next_after':rows[limit-1][0] if len(rows)>limit else None}

def oldest_expiration(db,*,now=None,user_id=None):
    from sqlalchemy import func
    with db.transaction() as s:return s.scalar(select(func.min(BrowserSession.expires)).where(*retention_scope(now=now,user_id=user_id)))

def expired_age(db,*,now=None,user_id=None):
    stamp=retention_cutoff(now);old=oldest_expiration(db,now=stamp,user_id=user_id)
    return None if old is None else stamp-old

def retention_report(db,*,now=None,user_id=None):
    stamp=retention_cutoff(now)
    return {'cutoff':stamp,'expired':expired_session_count(db,now=stamp,user_id=user_id),'oldest':oldest_expiration(db,now=stamp,user_id=user_id)}

def prune_session_batches(db,*,limit=250,max_batches=10,now=None,user_id=None):
    if type(max_batches) is not int or not 1<=max_batches<=100:raise ValueError('Invalid batch budget')
    stamp=retention_cutoff(now)
    removed=0
    for i in range(max_batches):
        result=prune_browser_sessions(db,limit=limit,now=stamp,user_id=user_id);removed+=result['removed']
        if not result['more']:return {'removed':removed,'batches':i+1,'more':False}
    return {'removed':removed,'batches':max_batches,'more':True}

def require_retention_budget(db,maximum,*,now=None,user_id=None):
    if type(maximum) is not int or maximum<0:raise ValueError('Invalid session budget')
    report=retention_report(db,now=now,user_id=user_id)
    if report['expired']>maximum:raise RuntimeError('Expired session budget exceeded')
    return report

def prune_owner_sessions(db,user_id,*,authorize,actor,**options):
    from .orm_tools import sync_call
    if type(user_id) is not int or not 1<=user_id<2**63:raise ValueError('Invalid owner')
    if actor is None or not callable(authorize) or sync_call(authorize,actor,user_id) is not True:raise PermissionError('Session pruning denied')
    return prune_session_batches(db,user_id=user_id,**options)
