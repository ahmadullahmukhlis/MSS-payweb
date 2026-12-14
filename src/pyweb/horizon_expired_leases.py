"""Inspect expired running job leases without revealing payloads or lease tokens."""
import time
from sqlalchemy import select
from .queue import Queue,Job

def expired_leases(queue,actor,names,authorize,*,after=0,limit=100,now=None):
    if not isinstance(queue,Queue) or not callable(authorize):
        raise TypeError("Queue and explicit policy required")
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100:
        raise ValueError("Expected registered job names")
    if any(not isinstance(n,str) or n not in queue.handlers for n in names) or len(set(names))!=len(names):
        raise ValueError("Invalid job names")
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid pagination")
    if actor is None or any(authorize(actor,n) is not True for n in names):
        raise PermissionError("Lease inventory denied")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid time")
    stmt=select(Job.id,Job.name,Job.attempts,Job.lease_until).where(Job.id>after,
         Job.name.in_(names),Job.state=="running",Job.lease_until<=stamp).order_by(Job.id).limit(limit+1)
    with queue.db.transaction() as s:rows=s.execute(stmt).all()
    return {"jobs":[{"id":i,"name":n,"attempts":a,"expired_seconds":stamp-e} for i,n,a,e in rows[:limit]],
            "next_after":rows[limit-1][0] if len(rows)>limit else None}
