"""Bounded maintenance for expired channel memberships."""
from sqlalchemy import select,delete,tuple_
from .broadcast_shared_presence import Presence,PresenceMember

def prune_presence(service,*,limit=250):
    if not isinstance(service,Presence):
        raise TypeError("Presence service required")
    if type(limit) is not int or not 1<=limit<=400:
        raise ValueError("Invalid batch limit")
    cutoff=int(service.clock())
    with service.db.transaction() as session:
        keys=list(session.execute(select(PresenceMember.channel,PresenceMember.connection)
            .where(PresenceMember.expires<=cutoff)
            .order_by(PresenceMember.channel,PresenceMember.connection).limit(limit+1)))
        if not keys:return {"removed":0,"more":False}
        pairs=[tuple(row) for row in keys[:limit]]
        removed=session.execute(delete(PresenceMember).where(
            tuple_(PresenceMember.channel,PresenceMember.connection).in_(pairs),
            PresenceMember.expires<=cutoff)).rowcount
        return {"removed":removed,"more":len(keys)>limit}
