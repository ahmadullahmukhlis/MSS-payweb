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


def scoped_social_retention(db,providers,*,actor,authorize,limit=250,now=None,dry_run=True):
    """Prune expired attempts without exposing authentication state or verifiers."""
    import re
    from .orm_tools import sync_call
    if (not isinstance(providers,(list,tuple)) or not 1<=len(providers)<=100
            or any(not isinstance(p,str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}",p) for p in providers)
            or len(set(providers))!=len(providers) or type(limit) is not int or not 1<=limit<=500
            or type(dry_run) is not bool):
        raise ValueError("Invalid retention selection")
    providers=tuple(providers)
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**31:
        raise ValueError("Invalid cutoff")
    action="preview" if dry_run else "prune"
    if actor is None or not callable(authorize) or any(
            sync_call(authorize,actor,p,action) is not True for p in providers):
        raise PermissionError("Retention denied")
    selected=dict.fromkeys(providers,0)
    criteria=(SocialAttempt.provider.in_(providers),SocialAttempt.expires<=stamp)
    with db.transaction() as s:
        rows=s.execute(select(SocialAttempt.state_digest,SocialAttempt.provider)
            .where(*criteria).order_by(SocialAttempt.expires,SocialAttempt.state_digest).limit(limit+1)).all()
        keys=[]
        for key,provider in rows[:limit]:
            keys.append(key)
            selected[provider]+=1
        removed=0
        if keys and not dry_run:
            removed=s.execute(delete(SocialAttempt).where(*criteria,
                SocialAttempt.state_digest.in_(keys))).rowcount
    return {"selected":selected,"removed":removed,"more":len(rows)>limit,"cutoff":stamp}
