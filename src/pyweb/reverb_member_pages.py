"""Bounded, policy-gated presence inventory."""
from sqlalchemy import select
from .broadcast_shared_presence import Presence, PresenceMember
from .redis_broadcast import NAME

def member_page(service, user, channel, subject, *, after=None, limit=100):
    if not isinstance(service,Presence) or not isinstance(channel,str) or not NAME.fullmatch(channel):
        raise ValueError("Invalid presence service or channel")
    if not isinstance(subject,str) or not 1<=len(subject)<=160:
        raise ValueError("Invalid subject")
    if user is None or service.authorize(user,channel,subject) is not True:
        raise PermissionError("Presence denied")
    if type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid page limit")
    if after is not None and (not isinstance(after,str) or not 1<=len(after)<=160):
        raise ValueError("Invalid cursor")
    stmt=select(PresenceMember.subject).where(PresenceMember.channel==channel,
        PresenceMember.expires>int(service.clock())).distinct()
    if after is not None:stmt=stmt.where(PresenceMember.subject>after)
    with service.db.transaction() as s:
        rows=list(s.scalars(stmt.order_by(PresenceMember.subject).limit(limit+1)))
    return {"members":rows[:limit],"next_after":rows[limit-1] if len(rows)>limit else None}
