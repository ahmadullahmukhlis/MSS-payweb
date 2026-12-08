from sqlalchemy import select,delete
from .distributed import Broadcast

def prune_channel(bus,channel,*,before,limit=500,confirmed=False):
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or type(before) is not int or before<0 or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid retention bounds")
    with bus.db.transaction() as s:
        conditions=(Broadcast.channel==channel,Broadcast.created<before)
        ids=list(s.scalars(select(Broadcast.id).where(*conditions).order_by(Broadcast.id).limit(limit)))
        if confirmed is not True or not ids:return {"selected":len(ids),"deleted":0}
        count=s.execute(delete(Broadcast).where(Broadcast.id.in_(ids),*conditions)).rowcount
        return {"selected":len(ids),"deleted":count}
