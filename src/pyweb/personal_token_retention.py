"""Bounded deletion of expired standalone personal tokens."""
import time
from sqlalchemy import select,delete
from .personal_tokens import PersonalTokens,PersonalToken
def prune_personal_tokens(service,*,limit=250,now=None):
    if not isinstance(service,PersonalTokens):raise TypeError("PersonalTokens required")
    if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid limit")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid time")
    with service.db.transaction() as s:
        ids=list(s.scalars(select(PersonalToken.id).where(PersonalToken.expires<=stamp).order_by(PersonalToken.id).limit(limit+1)))
        if not ids:return {"removed":0,"more":False}
        count=s.execute(delete(PersonalToken).where(PersonalToken.id.in_(ids[:limit]),PersonalToken.expires<=stamp)).rowcount
        return {"removed":count,"more":len(ids)>limit}

def token_retention_clock(now=None):
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError('Invalid time')
    return stamp

def token_retention_limit(limit):
    if type(limit) is not int or not 1<=limit<=500:raise ValueError('Invalid limit')
    return limit

def retention_owner(service,user,operation):
    if not isinstance(service,PersonalTokens):raise TypeError('PersonalTokens required')
    if not isinstance(user,dict) or type(user.get('id')) is not int or user['id']<1 or service.authorize(user,operation,frozenset()) is not True:raise PermissionError('Token maintenance denied')
    return user['id']

def token_expiry_state(expires,now,*,warning_seconds=86400):
    if type(expires) is not int or expires<0 or type(warning_seconds) is not int or not 0<=warning_seconds<=31536000:raise ValueError('Invalid expiry')
    now=token_retention_clock(now)
    return 'expired' if expires<=now else 'expiring' if expires<=now+warning_seconds else 'active'

def token_expiry_summary(service,user,*,now=None,warning_seconds=86400):
    from sqlalchemy import func,case
    owner=retention_owner(service,user,'list');stamp=token_retention_clock(now);token_expiry_state(stamp,stamp,warning_seconds=warning_seconds)
    with service.db.transaction() as s:
        count,expired,expiring=s.execute(select(func.count(),func.sum(case((PersonalToken.expires<=stamp,1),else_=0)),func.sum(case(((PersonalToken.expires>stamp)&(PersonalToken.expires<=stamp+warning_seconds),1),else_=0))).where(PersonalToken.owner==owner)).one()
    return {'total':count,'expired':expired or 0,'expiring':expiring or 0,'active':count-(expired or 0)-(expiring or 0)}

def token_expiry_page(service,user,*,state='expired',after='',limit=50,now=None,warning_seconds=86400):
    import re
    owner=retention_owner(service,user,'list');limit=token_retention_limit(limit);stamp=token_retention_clock(now);token_expiry_state(stamp,stamp,warning_seconds=warning_seconds)
    if not isinstance(after,str) or after and not re.fullmatch(r'[a-f0-9]{32}',after):raise ValueError('Invalid cursor')
    conditions={'expired':PersonalToken.expires<=stamp,'expiring':(PersonalToken.expires>stamp)&(PersonalToken.expires<=stamp+warning_seconds),'active':PersonalToken.expires>stamp+warning_seconds}
    if state not in conditions:raise ValueError('Unknown state')
    with service.db.transaction() as s:
        rows=s.execute(select(PersonalToken.id,PersonalToken.name,PersonalToken.expires).where(PersonalToken.owner==owner,PersonalToken.id>after,conditions[state]).order_by(PersonalToken.id).limit(limit+1)).all()
    return {'data':[{'id':r.id,'name':r.name,'expires':r.expires} for r in rows[:limit]],'next_after':rows[limit-1].id if len(rows)>limit else None}

def prune_owner_tokens(service,user,*,limit=250,now=None):
    owner=retention_owner(service,user,'revoke');limit=token_retention_limit(limit);stamp=token_retention_clock(now)
    with service.db.transaction() as s:
        condition=(PersonalToken.owner==owner,PersonalToken.expires<=stamp)
        ids=list(s.scalars(select(PersonalToken.id).where(*condition).order_by(PersonalToken.id).limit(limit+1)))
        removed=s.execute(delete(PersonalToken).where(*condition,PersonalToken.id.in_(ids[:limit]))).rowcount if ids else 0
    return {'removed':removed,'more':len(ids)>limit}

def prune_owner_batches(service,user,*,limit=250,max_batches=10,now=None):
    if type(max_batches) is not int or not 1<=max_batches<=100:raise ValueError('Invalid batch budget')
    stamp=token_retention_clock(now);total=0
    for i in range(max_batches):
        result=prune_owner_tokens(service,user,limit=limit,now=stamp);total+=result['removed']
        if not result['more']:return {'removed':total,'batches':i+1,'more':False}
    return {'removed':total,'batches':max_batches,'more':True}

def owner_expired_preview(service,user,*,limit=250,now=None):
    retention_owner(service,user,'revoke')
    page=token_expiry_page(service,user,limit=limit,now=now)
    return {'eligible':len(page['data']),'more':page['next_after'] is not None}

def retention_require_complete(report):
    if report['more']:raise RuntimeError('Token cleanup budget exhausted')
    return report
