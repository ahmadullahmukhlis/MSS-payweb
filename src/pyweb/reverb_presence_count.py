"""Aggregate active distinct subjects and connections for one permitted channel."""
from sqlalchemy import select,func
from .broadcast_shared_presence import Presence,PresenceMember
from .redis_broadcast import NAME

def presence_count(service,user,channel,subject):
    if not isinstance(service,Presence) or not isinstance(channel,str) or not NAME.fullmatch(channel):
        raise ValueError("Invalid channel")
    if not isinstance(subject,str) or not 1<=len(subject)<=160:raise ValueError("Invalid subject")
    if user is None or service.authorize(user,channel,subject) is not True:
        raise PermissionError("Presence denied")
    with service.db.transaction() as s:
        members,connections=s.execute(select(func.count(func.distinct(PresenceMember.subject)),func.count())
            .where(PresenceMember.channel==channel,PresenceMember.expires>int(service.clock()))).one()
    return {"members":members,"connections":connections}
