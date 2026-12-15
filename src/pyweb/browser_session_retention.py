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
