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
