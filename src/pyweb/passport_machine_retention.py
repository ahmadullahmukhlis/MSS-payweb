"""Bounded expired machine grant maintenance."""
import time
from sqlalchemy import select,delete
from .passport_machine import MachineCredentials,MachineGrant

def prune_machine_tokens(service,*,limit=500,now=None):
    if not isinstance(service,MachineCredentials):raise TypeError("Machine credentials required")
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid batch limit")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid timestamp")
    with service.db.transaction() as s:
        keys=list(s.scalars(select(MachineGrant.digest).where(MachineGrant.expires<=stamp).order_by(MachineGrant.digest).limit(limit+1)))
        if not keys:return {"removed":0,"more":False}
        removed=s.execute(delete(MachineGrant).where(MachineGrant.digest.in_(keys[:limit]),MachineGrant.expires<=stamp)).rowcount
        return {"removed":removed,"more":len(keys)>limit}
