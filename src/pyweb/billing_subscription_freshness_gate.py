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

def entitlement_customers(customers,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=500 or isinstance(customers,(str,bytes)):
        raise ValueError("Invalid customer inventory")
    rows=tuple(islice(customers,maximum+1))
    if len(rows)>maximum or any(not isinstance(k,str) or not 1<=len(k)<=255 for k in rows) or len(set(rows))!=len(rows):
        raise ValueError("Invalid customer inventory")
    return rows

def entitlement_batch(db,customers,*,statuses=("active","trialing"),max_age=300,now=None):
    customers=entitlement_customers(customers)
    now=int(time.time()) if now is None else now
    statuses=validate_freshness("validation",statuses,max_age,now)
    if not customers:return {}
    statement=select(Subscription.customer).where(Subscription.customer.in_(customers),Subscription.status.in_(statuses),Subscription.event_time>=now-max_age,Subscription.event_time<=now).distinct()
    with db.transaction() as s:eligible=set(s.scalars(statement))
    return {customer:customer in eligible for customer in customers}

def entitlement_batch_authorized(db,customers,*,actor,authorize,**options):
    from .orm_tools import sync_call
    customers=entitlement_customers(customers)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in customers):
        raise PermissionError("Entitlement denied")
    return entitlement_batch(db,customers,**options)

def entitlement_partition(results):
    if not isinstance(results,dict) or any(type(v) is not bool for v in results.values()):
        raise ValueError("Invalid entitlement results")
    entitlement_customers(results)
    return {"eligible":tuple(k for k,v in results.items() if v),"denied":tuple(k for k,v in results.items() if not v)}

def entitlement_require_batch(db,customers,*,actor,authorize,**options):
    results=entitlement_batch_authorized(db,customers,actor=actor,authorize=authorize,**options)
    if not results or not all(results.values()):raise PermissionError("Fresh entitlement unavailable")
    return results

def entitlement_batch_summary(results):
    partition=entitlement_partition(results)
    return {"count":len(results),"eligible":len(partition["eligible"]),"denied":len(partition["denied"])}

def entitlement_batch_changes(previous,current):
    entitlement_partition(previous);entitlement_partition(current)
    if previous.keys()!=current.keys():raise ValueError("Customer inventory changed")
    return {"granted":tuple(k for k,v in current.items() if v and not previous[k]),"revoked":tuple(k for k,v in current.items() if not v and previous[k])}

def entitlement_action(db,customer,handler,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if not callable(handler):raise TypeError("Expected handler")
    entitlement_require_batch(db,[customer],actor=actor,authorize=authorize,**options)
    return sync_call(handler,customer)

def entitlement_batch_dependency(db,current_user,customers_for,authorize,*,max_age=300):
    from fastapi import Depends,HTTPException
    from .orm_tools import sync_call
    if not all(callable(v) for v in (current_user,customers_for,authorize)):raise TypeError("Expected callbacks")
    validate_freshness("validation",("active","trialing"),max_age,0)
    def dependency(user=Depends(current_user)):
        if user is None:raise HTTPException(401,"Authentication required")
        try:return entitlement_require_batch(db,sync_call(customers_for,user),actor=user,authorize=authorize,max_age=max_age)
        except (ValueError,PermissionError):raise HTTPException(403,"Entitlement unavailable") from None
    return dependency

def entitlement_health(db,customers,*,actor,authorize,**options):
    return entitlement_batch_summary(entitlement_batch_authorized(db,customers,actor=actor,authorize=authorize,**options))

def entitlement_policy_inventory(policies,*,now):
    if not isinstance(policies,dict) or not 1<=len(policies)<=100:raise ValueError('Invalid policies')
    result={}
    for k,v in policies.items():
        if not isinstance(v,dict) or set(v)!={'statuses','max_age'}:raise ValueError('Invalid policy')
        result[k]={'statuses':validate_freshness(k,v['statuses'],v['max_age'],now),'max_age':v['max_age']}
    return result

def entitlement_policy_groups(policies,*,now):
    rows=entitlement_policy_inventory(policies,now=now);groups={}
    for k,v in rows.items():groups.setdefault((tuple(sorted(v['statuses'])),v['max_age']),[]).append(k)
    return {k:tuple(v) for k,v in groups.items()}

def entitlement_policy_evaluate(db,policies,*,now):
    groups=entitlement_policy_groups(policies,now=now);out={}
    for (statuses,max_age),customers in groups.items():out.update(entitlement_batch(db,customers,statuses=statuses,max_age=max_age,now=now))
    return {k:out[k] for k in policies}

def entitlement_policy_authorized(db,policies,*,actor,authorize,now):
    from .orm_tools import sync_call
    rows=entitlement_policy_inventory(policies,now=now)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in rows):raise PermissionError('Entitlement denied')
    return entitlement_policy_evaluate(db,rows,now=now)

def entitlement_policy_require(db,policies,**options):
    result=entitlement_policy_authorized(db,policies,**options)
    if not all(result.values()):raise PermissionError('Fresh entitlement unavailable')
    return result

def entitlement_policy_report(db,policies,**options):
    rows=entitlement_policy_authorized(db,policies,**options)
    return {**entitlement_batch_summary(rows),'results':rows}

def entitlement_policy_changes(before,after,*,now):
    a,b=(entitlement_policy_inventory(v,now=now) for v in (before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def entitlement_policy_restrict(before,after,*,now):
    a,b=(entitlement_policy_inventory(v,now=now) for v in (before,after))
    if not b.keys()<=a.keys() or any(not set(v['statuses'])<=set(a[k]['statuses']) or v['max_age']>a[k]['max_age'] for k,v in b.items()):raise ValueError('Entitlement policy expanded')
    return b

def entitlement_policy_digest(policies,*,now):
    import hashlib,json
    rows=entitlement_policy_inventory(policies,now=now)
    return hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()

def entitlement_policy_dependency(db,current_user,policies_for,authorize,*,clock=time.time):
    from fastapi import Depends,HTTPException
    from .orm_tools import sync_call
    if not all(callable(v) for v in (current_user,policies_for,authorize,clock)):raise TypeError('Expected callbacks')
    def dependency(user=Depends(current_user)):
        if user is None:raise HTTPException(401,'Authentication required')
        try:return entitlement_policy_require(db,sync_call(policies_for,user),actor=user,authorize=authorize,now=int(clock()))
        except (ValueError,PermissionError):raise HTTPException(403,'Entitlement unavailable') from None
    return dependency
