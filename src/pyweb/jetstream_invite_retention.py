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


def team_expired_invites(service,uid,team_id,*,now=None,limit=100,confirmed=False):
    """Owner-scoped maintenance. Return counts, never emails or token digests."""
    from .jetstream_invite_inventory import invite_clock
    if not isinstance(service,Teams):raise TypeError("Teams required")
    if any(type(v) is not int or not 1<=v<2**63 for v in (uid,team_id)):
        raise ValueError("Invalid identity")
    if type(limit) is not int or not 1<=limit<=500 or type(confirmed) is not bool:
        raise ValueError("Invalid retention selection")
    stamp=invite_clock(now)
    with service.db.transaction() as s:
        service._team(s,team_id,uid,owner=True,write=confirmed)
        scope=(TeamInvite.team_id==team_id,TeamInvite.expires<=stamp)
        rows=s.execute(select(TeamInvite.digest,TeamInvite.role).where(*scope)
            .order_by(TeamInvite.expires,TeamInvite.digest).limit(limit+1)).all()
        selected=rows[:limit]
        counts={"member":0,"admin":0}
        for _,role in selected:
            if role not in counts:raise ValueError("Invalid stored invitation role")
            counts[role]+=1
        removed=0
        if confirmed and selected:
            removed=s.execute(delete(TeamInvite).where(*scope,
                TeamInvite.digest.in_([d for d,_ in selected]))).rowcount
            if removed!=len(selected):raise RuntimeError("Invitation selection changed")
        return {"selected":len(selected),"roles":counts,"removed":removed,
                "more":len(rows)>limit,"cutoff":stamp}
