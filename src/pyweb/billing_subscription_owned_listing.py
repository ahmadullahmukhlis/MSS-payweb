from fastapi import APIRouter,Depends,Response,HTTPException
from sqlalchemy import select
from .billing import Subscription
def subscription_router(auth,customer_for):
    router=APIRouter(prefix="/billing")
    @router.get("/subscriptions")
    def listing(response:Response,after:str="",limit:int=50,user=Depends(auth.current_user)):
        if not 1<=limit<=100 or len(after)>255:raise HTTPException(422,"Invalid page")
        customer=customer_for(user)
        if not customer:raise HTTPException(404,"Billing customer unavailable")
        with auth.db.transaction() as s:
            rows=list(s.scalars(select(Subscription).where(Subscription.customer==customer,Subscription.id>after).order_by(Subscription.id).limit(limit+1)))
            items=[{"id":row.id,"status":row.status,"event_time":row.event_time} for row in rows[:limit]]
        response.headers["Cache-Control"]="no-store"
        return {"items":items,"next_cursor":items[-1]["id"] if len(rows)>limit else None}
    return router

def validate_page(customer,after,limit):
    import re
    if not isinstance(customer,str) or not re.fullmatch(r"cus_[A-Za-z0-9]{1,200}",customer) or not isinstance(after,str) or (after and not re.fullmatch(r"sub_[A-Za-z0-9]{1,200}",after)) or type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page")
    return customer,after,limit

def validate_statuses(statuses):
    if not isinstance(statuses,(tuple,list)) or len(statuses)>16 or any(not isinstance(s,str) or s not in ("active","trialing","past_due","unpaid","canceled","cancelled","incomplete","incomplete_expired","paused") for s in statuses):raise ValueError("Invalid status filter")
    return tuple(dict.fromkeys(statuses))

def subscription_record(row):
    import re
    if not isinstance(row.id,str) or not re.fullmatch(r"sub_[A-Za-z0-9]{1,200}",row.id) or type(row.event_time) is not int or row.event_time<0:raise ValueError("Invalid subscription record")
    validate_statuses([row.status])
    return {"id":row.id,"status":row.status,"event_time":row.event_time}

def owned_page(db,customer,*,after="",limit=50,statuses=()):
    validate_page(customer,after,limit);statuses=validate_statuses(statuses)
    statement=select(Subscription).where(Subscription.customer==customer,Subscription.id>after)
    if statuses:statement=statement.where(Subscription.status.in_(statuses))
    with db.transaction() as s:
        rows=[subscription_record(r) for r in s.scalars(statement.order_by(Subscription.id).limit(limit+1))]
    ids=[r["id"] for r in rows]
    if len(rows)>limit+1 or ids!=sorted(set(ids)) or any(i<=after for i in ids):raise ValueError("Invalid page sequence")
    return {"items":rows[:limit],"next_cursor":ids[limit-1] if len(rows)>limit else None}

def authorized_page(db,customer,*,actor,authorize,**options):
    if actor is None or not callable(authorize) or authorize(actor,customer) is not True:raise PermissionError("Subscription inventory denied")
    return owned_page(db,customer,**options)

def collect_pages(db,customer,*,actor,authorize,max_pages=10,limit=50,statuses=()):
    if type(max_pages) is not int or not 1<=max_pages<=20:raise ValueError("Invalid page budget")
    after="";items=[]
    for _ in range(max_pages):
        page=authorized_page(db,customer,actor=actor,authorize=authorize,after=after,limit=limit,statuses=statuses)
        items.extend(page["items"]);after=page["next_cursor"]
        if after is None:break
    return {"items":items,"next_cursor":after}

def status_counts(items):
    from collections import Counter
    return dict(Counter(r["status"] for r in items))

def inventory_report(page):
    return {"observed":len(page["items"]),"statuses":status_counts(page["items"]),"complete":page["next_cursor"] is None}

def require_complete(page):
    if page["next_cursor"] is not None:raise ValueError("Inventory incomplete")
    return page["items"]

def filtered_subscription_router(auth,customer_for):
    router=APIRouter(prefix="/billing")
    @router.get("/subscription-inventory")
    def listing(response:Response,after:str="",limit:int=50,status:str|None=None,user=Depends(auth.current_user)):
        customer=customer_for(user)
        if not customer:raise HTTPException(404,"Billing customer unavailable")
        try:page=owned_page(auth.db,customer,after=after,limit=limit,statuses=[status] if status else ())
        except ValueError:raise HTTPException(422,"Invalid inventory request") from None
        response.headers["Cache-Control"]="no-store"
        return page
    return router
