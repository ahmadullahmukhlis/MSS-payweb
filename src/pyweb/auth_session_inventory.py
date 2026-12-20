from sqlalchemy import select,func
from .security import BrowserSession
import time

def session_inventory(auth,user_id,*,clock=time.time):
    if type(user_id) is not int or not 1<=user_id<2**63 or not callable(clock):raise ValueError("Invalid session inventory policy")
    stamp=clock()
    if type(stamp) not in (int,float) or not 0<=stamp<2**63:raise ValueError("Invalid clock")
    with auth.db.transaction() as s:
        active,total=s.execute(select(func.count().filter(BrowserSession.expires>int(stamp)),func.count()).where(BrowserSession.user_id==user_id)).one()
    return {"active":active,"expired":total-active,"total":total}

def session_count(auth,user_id,*,clock=time.time):
    return session_inventory(auth,user_id,clock=clock)["active"]

def validate_inventory(uid,now,limit):
    if type(uid) is not int or not 1<=uid<2**63 or type(now) is not int or now<0 or type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid inventory bounds")
    return uid,now,limit

def inventory_clock(clock):
    import math
    value=clock()
    if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=253402300799:raise ValueError("Invalid clock")
    return int(value)

def expiry_page(auth,uid,*,now,limit=100):
    validate_inventory(uid,now,limit)
    with auth.db.transaction() as s:
        rows=tuple(s.scalars(select(BrowserSession.expires).where(BrowserSession.user_id==uid,BrowserSession.expires>now).order_by(BrowserSession.expires).limit(limit+1)))
    if len(rows)>limit+1 or any(type(v) is not int or v<=now for v in rows):raise ValueError("Invalid expiry result")
    return {"expires":rows[:limit],"truncated":len(rows)>limit,"as_of":now}

def remaining_lifetimes(page):
    now=page["as_of"];validate_inventory(1,now,1)
    return tuple(max(0,v-now) for v in page["expires"])

def expiry_buckets(page,*,soon=300):
    if type(soon) is not int or not 1<=soon<=86400:raise ValueError("Invalid window")
    remaining=remaining_lifetimes(page)
    return {"within_window":sum(v<=soon for v in remaining),"beyond_window":sum(v>soon for v in remaining)}

def expiry_report(page,*,soon=300):
    rows=remaining_lifetimes(page)
    return {"observed":len(rows),"truncated":page["truncated"],"as_of":page["as_of"],"next_expiry_seconds":min(rows,default=None),**expiry_buckets(page,soon=soon)}

def require_complete_inventory(page):
    if page["truncated"] is not False:raise ValueError("Inventory truncated")
    return page

def authorized_inventory(auth,uid,*,actor,authorize,clock,limit=100):
    now=inventory_clock(clock);validate_inventory(uid,now,limit)
    if actor is None or not callable(authorize) or authorize(actor,uid) is not True:raise PermissionError("Inventory denied")
    return expiry_page(auth,uid,now=now,limit=limit)

def inventory_report(auth,uid,*,actor,authorize,clock,limit=100,soon=300):
    return expiry_report(authorized_inventory(auth,uid,actor=actor,authorize=authorize,clock=clock,limit=limit),soon=soon)

def expiry_inventory_router(auth,*,clock=None,limit=100,soon=300):
    import time
    from fastapi import APIRouter,Depends,Response
    clock=time.time if clock is None else clock
    validate_inventory(1,0,limit)
    if type(soon) is not int or not 1<=soon<=86400:raise ValueError("Invalid window")
    router=APIRouter(prefix="/auth/session",tags=["auth"])
    @router.get("/expiry-inventory")
    def inventory(response:Response,user=Depends(auth.current_user)):
        response.headers["Cache-Control"]="no-store"
        return expiry_report(expiry_page(auth,user["id"],now=inventory_clock(clock),limit=limit),soon=soon)
    return router
