import time
from sqlalchemy import update
from .distributed import Lease

def renew(leases,key,owner,ttl,*,clock=time.time):
    if type(ttl) is not int or ttl<1 or not owner:raise ValueError("Invalid lease")
    now=int(clock())
    with leases.db.transaction() as s:
        return s.execute(update(Lease).where(Lease.key==key,Lease.owner==owner,Lease.expires>now).values(expires=now+ttl)).rowcount==1
