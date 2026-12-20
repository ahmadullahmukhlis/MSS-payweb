from sqlalchemy import select
from .billing import Subscription
import time
def fresh_entitlement(db,customer,*,statuses=("active","trialing"),max_age=300,now=None):
    if not isinstance(customer,str) or not customer or type(max_age) is not int or max_age<1:raise ValueError("Invalid entitlement settings")
    statuses=tuple(statuses)
    if not statuses:return False
    now=int(time.time()) if now is None else now
    with db.transaction() as s:
        statement=select(Subscription.id).where(Subscription.customer==customer,Subscription.status.in_(statuses),Subscription.event_time>=now-max_age,Subscription.event_time<=now).limit(1)
        return s.scalar(statement) is not None

def validate_freshness(customer,statuses,max_age,now):
    if not isinstance(customer,str) or not 1<=len(customer)<=255 or not isinstance(statuses,(tuple,list)) or not 1<=len(statuses)<=16 or any(s not in ("active","trialing") for s in statuses) or type(max_age) is not int or not 1<=max_age<=86400 or type(now) is not int or now<0:
        raise ValueError("Invalid entitlement settings")
    return tuple(dict.fromkeys(statuses))

def event_age(event_time,now):
    if type(event_time) is not int or type(now) is not int or event_time<0 or now<0:
        raise ValueError("Invalid timestamp")
    return now-event_time

def event_is_fresh(event_time,now,max_age):
    if type(max_age) is not int or max_age<1:
        raise ValueError("Invalid age")
    return 0<=event_age(event_time,now)<=max_age

def entitlement_rows(db,customer,*,statuses=("active","trialing"),max_age=300,now=None,limit=100):
    now=int(time.time()) if now is None else now
    statuses=validate_freshness(customer,statuses,max_age,now)
    if type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid limit")
    statement=select(Subscription.id,Subscription.status,Subscription.event_time).where(Subscription.customer==customer,Subscription.status.in_(statuses),Subscription.event_time>=now-max_age,Subscription.event_time<=now).order_by(Subscription.event_time.desc(),Subscription.id).limit(limit+1)
    with db.transaction() as s:
        rows=list(s.execute(statement))
    return {"items":tuple({"id":i,"status":status,"event_time":t} for i,status,t in rows[:limit]),"truncated":len(rows)>limit,"now":now}

def freshness_report(page):
    rows=page["items"]
    ages=tuple(event_age(row["event_time"],page["now"]) for row in rows)
    return {"eligible":bool(rows),"count":len(rows),"oldest_age":max(ages) if ages else None,"truncated":page["truncated"]}

def authorized_entitlement_report(db,customer,*,actor,authorize,**options):
    if actor is None or not callable(authorize) or authorize(actor,customer) is not True:
        raise PermissionError("Entitlement denied")
    return freshness_report(entitlement_rows(db,customer,**options))

def strict_entitlement(db,customer,*,statuses=("active","trialing"),max_age=300,now=None):
    now=int(time.time()) if now is None else now
    statuses=validate_freshness(customer,statuses,max_age,now)
    return fresh_entitlement(db,customer,statuses=statuses,max_age=max_age,now=now)

def require_entitlement(db,customer,**options):
    if not strict_entitlement(db,customer,**options):
        raise PermissionError("Fresh entitlement unavailable")
    return True

def remaining_freshness(event_time,now,max_age):
    return max_age-event_age(event_time,now) if event_is_fresh(event_time,now,max_age) else 0

def entitlement_dependency(db,customer_for,current_user,*,max_age=300):
    from fastapi import Depends,HTTPException
    if not callable(customer_for) or not callable(current_user):
        raise TypeError("Dependencies required")
    validate_freshness("validation",("active","trialing"),max_age,0)
    def check(user=Depends(current_user)):
        customer=customer_for(user)
        if user is None or not customer or not strict_entitlement(db,customer,max_age=max_age):
            raise HTTPException(403,"Entitlement unavailable")
        return user
    return check
