"""Bounded maintenance for expired social login attempts."""
import time
from sqlalchemy import select,delete
from .social import SocialAttempt

def prune_social_attempts(db,*,limit=250,now=None):
    if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid cleanup limit")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid cutoff")
    with db.transaction() as s:
        keys=list(s.scalars(select(SocialAttempt.state_digest).where(SocialAttempt.expires<=stamp)
            .order_by(SocialAttempt.state_digest).limit(limit+1)))
        if not keys:return {"removed":0,"more":False}
        count=s.execute(delete(SocialAttempt).where(SocialAttempt.state_digest.in_(keys[:limit]),
            SocialAttempt.expires<=stamp)).rowcount
        return {"removed":count,"more":len(keys)>limit}
