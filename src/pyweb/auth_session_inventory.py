from sqlalchemy import select
from .security import BrowserSession

def session_count(auth,user_id):
    from sqlalchemy import func
    import time
    with auth.db.transaction() as s:
        return s.scalar(select(func.count()).select_from(BrowserSession).where(BrowserSession.user_id==user_id,BrowserSession.expires>int(time.time())))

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
    now=int((clock or time.time)())
    with auth.db.transaction() as s:
        rows=list(s.scalars(select(BrowserSession.expires).where(BrowserSession.user_id==user_id,BrowserSession.expires>now).order_by(BrowserSession.expires).limit(limit+1)))
    return {"expires":tuple(rows[:limit]),"now":now,"truncated":len(rows)>limit}

def remaining_lifetimes(page):
    return tuple(max(0,v-page["now"]) for v in page["expires"])

def expiry_bounds(page):
    rows=page["expires"]
    return (min(rows),max(rows)) if rows else None

def expiring_count(page,within):
    if type(within) is not int or within<0:raise ValueError("Invalid expiry window")
    return sum(v<=within for v in remaining_lifetimes(page))

def inventory_report(page,*,within=300):
    return {"sample_count":len(page["expires"]),"bounds":expiry_bounds(page),"expiring":expiring_count(page,within),"truncated":page["truncated"]}

def authorized_session_report(auth,user_id,*,actor,authorize,limit=100,within=300,clock=None):
    return inventory_report(session_expiries(auth,user_id,actor=actor,authorize=authorize,limit=limit,clock=clock),within=within)

def require_complete_inventory(page):
    if page["truncated"] is not False:raise RuntimeError("Session inventory incomplete")
    return page

def require_session_capacity(page,maximum):
    if type(maximum) is not int or maximum<1:raise ValueError("Invalid capacity")
    require_complete_inventory(page)
    if len(page["expires"])>=maximum:raise RuntimeError("Session capacity reached")
    return maximum-len(page["expires"])
