from sqlalchemy import select,func,case
from .queue import Job
import time
from math import isfinite
from itertools import islice

def lease_health(queue,*,max_expired=0,clock=time.time,names=None):
    if type(max_expired) is not int or max_expired<0 or not callable(clock):raise ValueError("Invalid threshold")
    stamp=clock()
    if type(stamp) not in (int,float) or not isfinite(stamp) or not 0<=stamp<2**31:raise ValueError("Invalid health clock")
    now=int(stamp)
    stmt=select(func.sum(case((Job.lease_until<=now,1),else_=0)),func.sum(case((Job.lease_until.is_(None),1),else_=0))).where(Job.state=="running")
    if names is not None:
        if isinstance(names,(str,bytes)):raise ValueError("Expected job names")
        names=tuple(islice(names,101))
        if not 1<=len(names)<=100 or any(not isinstance(n,str) or not n or len(n)>200 for n in names) or len(set(names))!=len(names):raise ValueError("Invalid job names")
        stmt=stmt.where(Job.name.in_(names))
    with queue.db.transaction() as s:expired,missing=s.execute(stmt).one()
    expired,missing=int(expired or 0),int(missing or 0)
    return {"healthy":expired+missing<=max_expired,"expired":expired,"missing":missing}
