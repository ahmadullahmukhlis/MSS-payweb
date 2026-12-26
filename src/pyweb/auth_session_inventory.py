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

def validate_user_id(user_id):
    if type(user_id) is not int or not 1<=user_id<2**63:raise ValueError("Invalid user identity")
    return user_id

def authorize_inventory(actor,user_id,authorize):
    validate_user_id(user_id)
    if actor is None or not callable(authorize) or authorize(actor,user_id) is not True:raise PermissionError("Session inventory denied")
    return user_id

def session_expiries(auth,user_id,*,actor,authorize,limit=100,clock=None):
    import time
    authorize_inventory(actor,user_id,authorize)
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid session limit")
    now=inventory_clock(time.time if clock is None else clock)
    with auth.db.transaction() as s:
        rows=list(s.scalars(select(BrowserSession.expires).where(BrowserSession.user_id==user_id,BrowserSession.expires>now).order_by(BrowserSession.expires).limit(limit+1)))
    return {"expires":tuple(rows[:limit]),"now":now,"truncated":len(rows)>limit}

def sample_remaining_lifetimes(page):
    return tuple(max(0,v-page["now"]) for v in page["expires"])

def expiry_bounds(page):
    rows=page["expires"]
    return (min(rows),max(rows)) if rows else None

def expiring_count(page,within):
    if type(within) is not int or within<0:raise ValueError("Invalid expiry window")
    return sum(v<=within for v in sample_remaining_lifetimes(page))

def expiry_sample_report(page,*,within=300):
    return {"sample_count":len(page["expires"]),"bounds":expiry_bounds(page),"expiring":expiring_count(page,within),"truncated":page["truncated"]}

def authorized_session_report(auth,user_id,*,actor,authorize,limit=100,within=300,clock=None):
    return expiry_sample_report(session_expiries(auth,user_id,actor=actor,authorize=authorize,limit=limit,clock=clock),within=within)

def require_complete_expiry_sample(page):
    if page["truncated"] is not False:raise RuntimeError("Session inventory incomplete")
    return page

def require_session_capacity(page,maximum):
    if type(maximum) is not int or maximum<1:raise ValueError("Invalid capacity")
    require_complete_expiry_sample(page)
    if len(page["expires"])>=maximum:raise RuntimeError("Session capacity reached")
    return maximum-len(page["expires"])

def session_window_bounds(now,within):
    validate_inventory(1,now,1)
    if type(within) is not int or not 1<=within<=2592000:raise ValueError("Invalid expiry window")
    return now,now+within

def session_window_counts(auth,uid,*,now,within):
    validate_user_id(uid);start,end=session_window_bounds(now,within)
    with auth.db.transaction() as s:
        expired,soon,later=s.execute(select(func.count().filter(BrowserSession.expires<=start),func.count().filter(BrowserSession.expires>start,BrowserSession.expires<=end),func.count().filter(BrowserSession.expires>end)).where(BrowserSession.user_id==uid)).one()
    return {"expired":expired,"expiring":soon,"later":later}

def session_authorized_window(auth,uid,*,actor,authorize,clock,within):
    authorize_inventory(actor,uid,authorize)
    return session_window_counts(auth,uid,now=inventory_clock(clock),within=within)

def session_expired_cleanup(auth,uid,*,now,actor,authorize,confirmed=False):
    from sqlalchemy import delete
    authorize_inventory(actor,uid,authorize);validate_inventory(uid,now,1)
    if confirmed is not True:raise PermissionError("Confirmation required")
    with auth.db.transaction() as s:
        return s.execute(delete(BrowserSession).where(BrowserSession.user_id==uid,BrowserSession.expires<=now)).rowcount

def session_window_report(counts):
    if set(counts)!={"expired","expiring","later"} or any(type(v) is not int or v<0 for v in counts.values()):raise ValueError("Invalid counts")
    return {**counts,"active":counts["expiring"]+counts["later"],"total":sum(counts.values())}

def session_window_capacity(counts,maximum):
    if type(maximum) is not int or maximum<1:raise ValueError("Invalid capacity")
    return max(0,maximum-session_window_report(counts)["active"])

def session_window_require_capacity(counts,maximum):
    available=session_window_capacity(counts,maximum)
    if not available:raise RuntimeError("Session capacity reached")
    return available

def session_window_changes(previous,current):
    a,b=map(session_window_report,(previous,current))
    return {k:b[k]-a[k] for k in a}

def session_window_dependency(auth,*,clock,within):
    from fastapi import Depends
    session_window_bounds(0,within)
    def dependency(user=Depends(auth.current_user)):
        return session_window_report(session_window_counts(auth,user["id"],now=inventory_clock(clock),within=within))
    return dependency

def session_window_router(auth,*,clock,within=300):
    from fastapi import APIRouter,Depends,Response
    dep=session_window_dependency(auth,clock=clock,within=within)
    router=APIRouter(prefix="/auth/session")
    @router.get("/expiry-window")
    def report(response:Response,counts=Depends(dep)):
        response.headers["Cache-Control"]="no-store"
        return counts
    return router


def session_expiry_window(now,through):
    if type(now) is not int or type(through) is not int or not 0<=now<through<=253402300799:raise ValueError("Invalid expiry window")
    return now,through

def session_expiry_window_count(auth,uid,now,through):
    validate_user_id(uid);session_expiry_window(now,through)
    with auth.db.transaction() as s:return s.scalar(select(func.count()).select_from(BrowserSession).where(BrowserSession.user_id==uid,BrowserSession.expires>now,BrowserSession.expires<=through))

def session_expiry_window_authorized(auth,uid,now,through,*,actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,uid) is not True:raise PermissionError("Inventory denied")
    return session_expiry_window_count(auth,uid,now,through)

def session_expiry_boundaries(now,boundaries):
    if not isinstance(boundaries,(list,tuple)) or not 1<=len(boundaries)<=20:raise ValueError("Invalid boundaries")
    for a,b in zip((now,*boundaries),boundaries):session_expiry_window(a,b)
    return tuple(boundaries)

def session_expiry_distribution(auth,uid,now,boundaries):
    validate_user_id(uid);boundaries=session_expiry_boundaries(now,boundaries)
    expressions=[func.count().filter(BrowserSession.expires>a,BrowserSession.expires<=b) for a,b in zip((now,*boundaries),boundaries)]
    with auth.db.transaction() as s:values=s.execute(select(*expressions).select_from(BrowserSession).where(BrowserSession.user_id==uid)).one()
    return {end:count for end,count in zip(boundaries,values)}

def session_expiry_distribution_report(distribution):
    if not isinstance(distribution,dict) or any(type(k) is not int or type(v) is not int or v<0 for k,v in distribution.items()):raise ValueError("Invalid distribution")
    return {"total":sum(distribution.values()),"windows":tuple(sorted(distribution.items()))}

def session_capacity_report(inventory,maximum):
    if type(maximum) is not int or maximum<1 or type(inventory.get("active")) is not int or inventory["active"]<0:raise ValueError("Invalid capacity")
    return {"maximum":maximum,"active":inventory["active"],"available":max(0,maximum-inventory["active"]),"admitted":inventory["active"]<maximum}

def session_capacity_require(inventory,maximum):
    row=session_capacity_report(inventory,maximum)
    if not row["admitted"]:raise RuntimeError("Session capacity reached")
    return row

def session_capacity_fleet(inventories,maximum):
    if not isinstance(inventories,dict) or len(inventories)>1000:raise ValueError("Invalid fleet")
    return {k:session_capacity_report(v,maximum) for k,v in inventories.items()}

def session_capacity_response(inventory,maximum):
    from starlette.responses import JSONResponse
    return JSONResponse(session_capacity_report(inventory,maximum),headers={"Cache-Control":"no-store","Vary":"Authorization, Cookie"})


def session_capacity_admission(inventory,maximum,*,requested=1):
    """Estimate capacity for a batch; actual creation needs atomic admission."""
    if type(requested) is not int or not 1<=requested<=1000:
        raise ValueError("Invalid requested sessions")
    row=session_capacity_report(inventory,maximum)
    return {**row,"requested":requested,"admitted":requested<=row["available"],
            "deficit":max(0,requested-row["available"])}
