"""List active team invitations without exposing invitation token digests."""
import time
from sqlalchemy import select
from .teams import Teams,TeamInvite

def pending_invites(service,uid,team_id,*,after=None,limit=50,now=None):
    if not isinstance(service,Teams):raise TypeError("Teams required")
    if any(type(v) is not int or not 1<=v<2**63 for v in (uid,team_id)):
        raise ValueError("Invalid identity")
    if type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Invalid page size")
    if after is not None and (not isinstance(after,str) or not 1<=len(after)<=254):
        raise ValueError("Invalid cursor")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid time")
    with service.db.transaction() as s:
        service._team(s,team_id,uid,owner=True)
        stmt=select(TeamInvite.email,TeamInvite.role,TeamInvite.expires).where(
            TeamInvite.team_id==team_id,TeamInvite.expires>stamp)
        if after is not None:stmt=stmt.where(TeamInvite.email>after)
        rows=s.execute(stmt.order_by(TeamInvite.email).limit(limit+1)).all()
    return {"invitations":[{"email":e,"role":r,"expires":x} for e,r,x in rows[:limit]],
            "next_after":rows[limit-1][0] if len(rows)>limit else None}
