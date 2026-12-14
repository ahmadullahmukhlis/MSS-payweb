"""Internal maintenance for expired team invitations."""
import time
from sqlalchemy import select,delete
from .teams import Teams,TeamInvite
def prune_invites(service,*,limit=250,now=None):
    if not isinstance(service,Teams):raise TypeError("Teams required")
    if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid batch size")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid time")
    with service.db.transaction() as s:
        keys=list(s.scalars(select(TeamInvite.digest).where(TeamInvite.expires<=stamp).order_by(TeamInvite.digest).limit(limit+1)))
        if not keys:return {"removed":0,"more":False}
        removed=s.execute(delete(TeamInvite).where(TeamInvite.digest.in_(keys[:limit]),TeamInvite.expires<=stamp)).rowcount
        return {"removed":removed,"more":len(keys)>limit}
