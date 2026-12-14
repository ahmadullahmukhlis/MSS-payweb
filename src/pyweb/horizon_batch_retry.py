"""Retry a bounded selection of failed standalone jobs atomically."""
import time
from sqlalchemy import select,update
from .queue import Queue,Job
def retry_failed_jobs(queue,actor,identities,authorize,*,now=None):
    if not isinstance(queue,Queue) or not callable(authorize):raise TypeError("Queue and policy required")
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(type(i) is not int or not 1<=i<2**63 for i in identities) or len(set(identities))!=len(identities):
        raise ValueError("Invalid job selection")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid time")
    if actor is None:raise PermissionError("Retry denied")
    with queue.db.transaction() as s:
        rows=s.execute(select(Job.id,Job.name).where(Job.id.in_(identities),Job.state=="failed",Job.group_id.is_(None),Job.name.in_(tuple(queue.handlers))).order_by(Job.id).with_for_update()).all()
        if len(rows)!=len(identities) or any(authorize(actor,i,n) is not True for i,n in rows):
            raise PermissionError("Job selection unavailable")
        count=s.execute(update(Job).where(Job.id.in_(identities),Job.state=="failed",Job.group_id.is_(None)).values(state="pending",attempts=0,error=None,available=stamp,lease_token=None,lease_until=None)).rowcount
        if count!=len(identities):raise RuntimeError("Concurrent job state change")
    return {"retried":sorted(identities)}
