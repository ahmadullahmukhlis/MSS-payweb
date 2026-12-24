"""Bounded maintenance for expired channel memberships."""
from sqlalchemy import select,delete,tuple_
from .broadcast_shared_presence import Presence,PresenceMember

def prune_presence(service,*,limit=250):
    if not isinstance(service,Presence):
        raise TypeError("Presence service required")
    if type(limit) is not int or not 1<=limit<=400:
        raise ValueError("Invalid batch limit")
    cutoff=presence_retention_cutoff(service)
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

def presence_retention_cutoff(service):
    if not isinstance(service,Presence): raise TypeError("Presence required")
    value=service.clock()
    if type(value) not in (int,float) or not __import__("math").isfinite(value) or not 0<=value<2**63: raise ValueError("Invalid clock")
    return int(value)

def presence_expired_count(service):
    from sqlalchemy import func
    cutoff=presence_retention_cutoff(service)
    with service.db.transaction() as s: return s.scalar(select(func.count()).select_from(PresenceMember).where(PresenceMember.expires<=cutoff))

def presence_expired_channels(service,*,limit=250):
    if type(limit) is not int or not 1<=limit<=400: raise ValueError("Invalid limit")
    cutoff=presence_retention_cutoff(service)
    with service.db.transaction() as s: return tuple(s.scalars(select(PresenceMember.channel).where(PresenceMember.expires<=cutoff).distinct().order_by(PresenceMember.channel).limit(limit)))

def presence_retention_plan(service,*,limit=250):
    if type(limit) is not int or not 1<=limit<=400: raise ValueError("Invalid limit")
    cutoff=presence_retention_cutoff(service)
    with service.db.transaction() as s: rows=list(s.execute(select(PresenceMember.channel,PresenceMember.connection).where(PresenceMember.expires<=cutoff).order_by(PresenceMember.channel,PresenceMember.connection).limit(limit+1)))
    return {"cutoff":cutoff,"keys":tuple(tuple(row) for row in rows[:limit]),"more":len(rows)>limit}

def presence_retention_report(service,*,limit=250):
    plan=presence_retention_plan(service,limit=limit)
    return {"cutoff":plan["cutoff"],"selected":len(plan["keys"]),"more":plan["more"]}

def presence_prune_channel(service,channel,*,actor,authorize,limit=250):
    from .orm_tools import sync_call
    from .redis_broadcast import NAME
    if not isinstance(channel,str) or not NAME.fullmatch(channel) or type(limit) is not int or not 1<=limit<=400: raise ValueError("Invalid channel prune")
    if actor is None or not callable(authorize) or sync_call(authorize,actor,channel) is not True: raise PermissionError("Pruning denied")
    cutoff=presence_retention_cutoff(service)
    with service.db.transaction() as s:
        keys=list(s.scalars(select(PresenceMember.connection).where(PresenceMember.channel==channel,PresenceMember.expires<=cutoff).order_by(PresenceMember.connection).limit(limit+1)))
        removed=s.execute(delete(PresenceMember).where(PresenceMember.channel==channel,PresenceMember.connection.in_(keys[:limit]),PresenceMember.expires<=cutoff)).rowcount if keys else 0
    return {"removed":removed,"more":len(keys)>limit}

def presence_prune_batches(service,*,limit=250,maximum_batches=10):
    if type(maximum_batches) is not int or not 1<=maximum_batches<=100: raise ValueError("Invalid batch budget")
    removed=0
    for batch in range(1,maximum_batches+1):
        result=prune_presence(service,limit=limit); removed+=result["removed"]
        if not result["more"]: return {"removed":removed,"batches":batch,"more":False}
    return {"removed":removed,"batches":maximum_batches,"more":True}

def presence_require_clean(service):
    if presence_expired_count(service): raise RuntimeError("Expired memberships remain")
    return True

def presence_prune_authorized(service,*,actor,authorize,limit=250):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,"prune") is not True: raise PermissionError("Pruning denied")
    return prune_presence(service,limit=limit)

def presence_retention_health(service,*,maximum=1000):
    if type(maximum) is not int or maximum<0: raise ValueError("Invalid threshold")
    count=presence_expired_count(service)
    return {"expired":count,"ready":count<=maximum}


def presence_prune_selection(service,channels,*,actor,authorize,limit=250,dry_run=False):
    """Prune at most limit expired connections across a permitted channel set.

    One cutoff and one transaction are used; renewed memberships are protected
    by the expiry predicate on deletion.
    """
    from .redis_broadcast import NAME
    from .orm_tools import sync_call
    if (not isinstance(service,Presence) or not isinstance(channels,(list,tuple))
            or not 1<=len(channels)<=100
            or any(not isinstance(c,str) or not NAME.fullmatch(c) for c in channels)
            or len(set(channels))!=len(channels)
            or type(limit) is not int or not 1<=limit<=400 or type(dry_run) is not bool):
        raise ValueError("Invalid retention selection")
    channels=tuple(channels)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,c) is not True for c in channels):
        raise PermissionError("Pruning denied")
    cutoff=presence_retention_cutoff(service)
    conditions=(PresenceMember.channel.in_(channels),PresenceMember.expires<=cutoff)
    with service.db.transaction() as s:
        keys=list(s.execute(select(PresenceMember.channel,PresenceMember.connection)
            .where(*conditions).order_by(PresenceMember.expires,PresenceMember.channel,PresenceMember.connection).limit(limit+1)))
        selected=[tuple(row) for row in keys[:limit]]
        removed=0
        if selected and not dry_run:
            removed=s.execute(delete(PresenceMember).where(*conditions,
                tuple_(PresenceMember.channel,PresenceMember.connection).in_(selected))).rowcount
    return {"removed":removed,"selected":len(selected),"more":len(keys)>limit,"cutoff":cutoff}
