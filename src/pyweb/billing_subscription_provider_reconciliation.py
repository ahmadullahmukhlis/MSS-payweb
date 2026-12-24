import re
from .billing import Subscription
from sqlalchemy import select
from .orm_tools import sync_call
class SubscriptionReconciler:
    def __init__(self,db,checkout):self.db,self.checkout=db,checkout
    def inspect(self,identity,customer):
        if not isinstance(identity,str) or not re.fullmatch(r"sub_[A-Za-z0-9]{1,200}",identity):raise ValueError("Invalid subscription")
        with self.db.transaction() as s:
            local=s.get(Subscription,identity)
            if local is None or local.customer!=customer:raise LookupError("Subscription unavailable")
            status,event_time=local.status,local.event_time
        response=self.checkout.client.get("https://api.stripe.com/v1/subscriptions/"+identity,auth=(self.checkout.secret,""))
        response.raise_for_status()
        remote=response.json()
        if remote.get("id")!=identity or remote.get("customer")!=customer or not isinstance(remote.get("status"),str):raise ValueError("Provider identity mismatch")
        return {"id":identity,"local_status":status,"provider_status":remote["status"],"event_time":event_time,"matches":status==remote["status"]}

def validate_subscription(identity):
    if not isinstance(identity,str) or not re.fullmatch(r"sub_[A-Za-z0-9]{1,200}",identity):raise ValueError("Invalid subscription")
    return identity

def validate_selection(ids):
    if not isinstance(ids,(tuple,list)) or not 1<=len(ids)<=50:raise ValueError("Invalid selection")
    ids=tuple(validate_subscription(i) for i in ids)
    if len(set(ids))!=len(ids):raise ValueError("Duplicate subscription")
    return ids

def validate_customer(customer):
    if not isinstance(customer,str) or not re.fullmatch(r"cus_[A-Za-z0-9]{1,200}",customer):raise ValueError("Invalid customer")
    return customer

def validate_result(row,identity):
    validate_subscription(identity)
    if not isinstance(row,dict) or row.get("id")!=identity or any(not isinstance(row.get(k),str) or not row[k] or len(row[k])>40 for k in ("local_status","provider_status")) or type(row.get("event_time")) is not int or row["event_time"]<0 or row.get("matches") is not (row["local_status"]==row["provider_status"]):raise ValueError("Invalid reconciliation result")
    return {k:row[k] for k in ("id","local_status","provider_status","event_time","matches")}

def inspect_authorized(reconciler,identity,customer,*,actor,authorize):
    validate_subscription(identity);validate_customer(customer)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,customer,identity) is not True:raise PermissionError("Reconciliation denied")
    return validate_result(reconciler.inspect(identity,customer),identity)

def inspect_batch(reconciler,ids,customer,*,actor,authorize):
    ids=validate_selection(ids);validate_customer(customer)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,customer,i) is not True for i in ids):raise PermissionError("Reconciliation denied")
    return tuple(inspect_authorized(reconciler,i,customer,actor=actor,authorize=authorize) for i in ids)

def mismatches(rows):
    return tuple(r["id"] for raw in rows if not (r:=validate_result(raw,raw["id"]))["matches"])

def reconciliation_report(rows):
    from collections import Counter
    rows=tuple(validate_result(r,r["id"]) for r in rows)
    bad=mismatches(rows)
    return {"count":len(rows),"matched":len(rows)-len(bad),"mismatches":bad,"provider_states":dict(Counter(r["provider_status"] for r in rows))}

def require_consistent(rows):
    report=reconciliation_report(rows)
    if report["mismatches"]:raise RuntimeError("Subscription reconciliation mismatch")
    return report

def reconcile_report(reconciler,ids,customer,**options):
    return reconciliation_report(inspect_batch(reconciler,ids,customer,**options))


def inspect_snapshot_batch(reconciler,ids,customer,*,actor,authorize):
    """Preflight all owners before provider I/O, using one local snapshot.

    Results are diagnostic observations, not entitlement grants or updates.
    """
    from .billing_subscription_owned_listing import validate_statuses
    if not isinstance(reconciler,SubscriptionReconciler):
        raise TypeError("Subscription reconciler required")
    ids=validate_selection(ids)
    validate_customer(customer)
    if actor is None or not callable(authorize) or any(
        sync_call(authorize,actor,customer,i) is not True for i in ids):
        raise PermissionError("Reconciliation denied")
    with reconciler.db.transaction() as s:
        rows={i:(status,stamp) for i,status,stamp in s.execute(
            select(Subscription.id,Subscription.status,Subscription.event_time)
            .where(Subscription.customer==customer,Subscription.id.in_(ids)))}
    if len(rows)!=len(ids):raise LookupError("Subscription selection unavailable")
    for status,stamp in rows.values():
        validate_statuses([status])
        if type(stamp) is not int or stamp<0:raise ValueError("Invalid event timestamp")
    results=[]
    for identity in ids:
        if sync_call(authorize,actor,customer,identity) is not True:
            raise PermissionError("Reconciliation denied")
        response=reconciler.checkout.client.get("https://api.stripe.com/v1/subscriptions/"+identity,
            auth=(reconciler.checkout.secret,""),follow_redirects=False,timeout=20)
        response.raise_for_status()
        remote=response.json()
        if not isinstance(remote,dict) or remote.get("id")!=identity or remote.get("customer")!=customer:
            raise ValueError("Provider identity mismatch")
        validate_statuses([remote.get("status")])
        status,stamp=rows[identity]
        results.append(validate_result({"id":identity,"local_status":status,
            "provider_status":remote["status"],"event_time":stamp,
            "matches":status==remote["status"]},identity))
    return tuple(results)
