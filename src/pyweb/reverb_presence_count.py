"""Aggregate active distinct subjects and connections for one permitted channel."""
from sqlalchemy import select,func
from .broadcast_shared_presence import Presence,PresenceMember
from .redis_broadcast import NAME

def presence_count(service,user,channel,subject):
    if not isinstance(service,Presence) or not isinstance(channel,str) or not NAME.fullmatch(channel):
        raise ValueError("Invalid channel")
    if not isinstance(subject,str) or not 1<=len(subject)<=160:raise ValueError("Invalid subject")
    if user is None or sync_call(service.authorize,user,channel,subject) is not True:
        raise PermissionError("Presence denied")
    with service.db.transaction() as s:
        members,connections=s.execute(select(func.count(func.distinct(PresenceMember.subject)),func.count())
            .where(PresenceMember.channel==channel,PresenceMember.expires>int(service.clock()))).one()
    return {"members":members,"connections":connections}

from .orm_tools import sync_call

def presence_channels(service,user,channels,subject):
    if not isinstance(service,Presence) or not isinstance(channels,(list,tuple)) or not 1<=len(channels)<=100 or any(not isinstance(c,str) or not NAME.fullmatch(c) for c in channels) or len(set(channels))!=len(channels):
        raise ValueError("Invalid channel selection")
    if not isinstance(subject,str) or not 1<=len(subject)<=160:
        raise ValueError("Invalid subject")
    if user is None or any(sync_call(service.authorize,user,c,subject) is not True for c in channels):
        raise PermissionError("Presence denied")
    return tuple(channels)

def presence_counts(service,user,channels,subject):
    channels=presence_channels(service,user,channels,subject)
    stamp=int(service.clock())
    stmt=select(PresenceMember.channel,func.count(func.distinct(PresenceMember.subject)),func.count()).where(PresenceMember.channel.in_(channels),PresenceMember.expires>stamp).group_by(PresenceMember.channel)
    with service.db.transaction() as s: rows={c:{"members":m,"connections":n} for c,m,n in s.execute(stmt)}
    return {c:rows.get(c,{"members":0,"connections":0}) for c in channels}

def presence_total(service,user,channels,subject):
    counts=presence_counts(service,user,channels,subject)
    return {"channels":len(counts),"member_channel_pairs":sum(v["members"] for v in counts.values()),"connections":sum(v["connections"] for v in counts.values())}

def presence_unique_members(service,user,channels,subject):
    channels=presence_channels(service,user,channels,subject)
    with service.db.transaction() as s:
        return s.scalar(select(func.count(func.distinct(PresenceMember.subject))).where(PresenceMember.channel.in_(channels),PresenceMember.expires>int(service.clock())))

def presence_subject_connections(service,user,channel,subject):
    presence_channels(service,user,[channel],subject)
    with service.db.transaction() as s:
        return s.scalar(select(func.count()).select_from(PresenceMember).where(PresenceMember.channel==channel,PresenceMember.subject==subject,PresenceMember.expires>int(service.clock())))

def presence_subject_channels(service,user,channels,subject):
    channels=presence_channels(service,user,channels,subject)
    with service.db.transaction() as s:
        found=set(s.scalars(select(PresenceMember.channel).where(PresenceMember.channel.in_(channels),PresenceMember.subject==subject,PresenceMember.expires>int(service.clock())).distinct()))
    return tuple(c for c in channels if c in found)

def presence_capacity_report(service,user,channels,subject,*,member_limit,connection_limit):
    if any(type(v) is not int or v<1 for v in (member_limit,connection_limit)):
        raise ValueError("Invalid capacity")
    rows=presence_counts(service,user,channels,subject)
    return {c:{**v,"member_remaining":max(0,member_limit-v["members"]),"connection_remaining":max(0,connection_limit-v["connections"]),"full":v["members"]>=member_limit or v["connections"]>=connection_limit} for c,v in rows.items()}

def presence_empty_channels(service,user,channels,subject):
    return tuple(c for c,v in presence_counts(service,user,channels,subject).items() if v["connections"]==0)

def presence_rank_channels(service,user,channels,subject):
    rows=presence_counts(service,user,channels,subject)
    return tuple(sorted(rows,key=lambda c:(-rows[c]["members"],-rows[c]["connections"],c)))

def presence_capacity_gate(service,user,channels,subject,**limits):
    rows=presence_capacity_report(service,user,channels,subject,**limits)
    return {"ready":not any(v["full"] for v in rows.values()),"channels":rows}


def presence_fleet_report(service,user,channels,subject,*,member_limit,connection_limit):
    """Report per-channel capacity from a single grouped count snapshot.

    Counts are advisory; this report does not reserve a connection slot.
    """
    rows=presence_capacity_report(service,user,channels,subject,
                                  member_limit=member_limit,connection_limit=connection_limit)
    return {"channels":rows,"ready":not any(row["full"] for row in rows.values()),
            "full_channels":tuple(c for c,row in rows.items() if row["full"]),
            "connections":sum(row["connections"] for row in rows.values()),
            "member_channel_pairs":sum(row["members"] for row in rows.values())}
