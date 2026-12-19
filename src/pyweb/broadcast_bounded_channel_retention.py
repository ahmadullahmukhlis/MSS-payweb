from sqlalchemy import select,delete
from .distributed import Broadcast

def prune_channel(bus,channel,*,before,limit=500,confirmed=False,after=0):
    if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(c)<32 or ord(c)==127 for c in channel) or type(before) is not int or not 0<=before<2**63 or type(limit) is not int or not 1<=limit<=1000 or type(confirmed) is not bool or type(after) is not int or not 0<=after<2**63:raise ValueError("Invalid retention bounds")
    with bus.db.transaction() as s:
        conditions=(Broadcast.channel==channel,Broadcast.created<before,Broadcast.id>after)
        ids=list(s.scalars(select(Broadcast.id).where(*conditions).order_by(Broadcast.id).limit(limit)))
        if not confirmed or not ids:return {"selected":len(ids),"deleted":0}
        count=s.execute(delete(Broadcast).where(Broadcast.id.in_(ids),*conditions)).rowcount
        return {"selected":len(ids),"deleted":count}
